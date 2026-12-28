"""R28 continuous synthetic SD lifecycle. Native CPU, no device API or firmware output.
R26 fixture builder supplies exact R25 bytes via callback only. Native test receives
mode via synthetic 7F00 read. Backend cursor changes only on successful command,
data delivery, or modeled post-stop readiness; never on host/raw-call boundaries.
"""
from pathlib import Path
import sys,json,hashlib,time
from collections import Counter
from cpu_provider import build_fixture
def sha(b):return hashlib.sha256(b).hexdigest()
def sector(n):return bytes((i*3+n)&255 for i in range(512))
def patch_ready(f):
 # Relocate this stop entry only, leave exact 0FDD and 0B0F intact.
 assert bytes(f[a] for a in range(0xa24,0xa2e))==bytes.fromhex("1e00cddd0f7bb7c837c9")
 assert not any(a in f for a in range(0xae8,0xb0f))
 # inactive: no command or readiness poll. active: exact stop, E checked;
 # then R25 bounded BF00 ready test; timeout E=FF, carry set.
 p=bytes.fromhex("2101c02aa623a623a63c28111e00cddd0f7bb7200bCDF50330061eff7bb737c91e00afc9")
 # Validate relative jumps by distinct offsets (branch targets below).
 # Offsets: first JR Z => inactive, second JR NZ => error,
 # third JR NC => success. Terminal fail retains E for nonzero CMD12.
 p=bytearray(p)
 # Compute by index, enforce before install.
 # decode indices via assertions:
 assert p[10]==0x28 and p[19]==0x20 and p[24]==0x30
 # error LD A,E at 28; success XOR A at 34; inactive LD E,0 at 32.
 # Recompute Z after ready timeout: caller_stop uses RET Z, and the
 # exhausted ready helper may leave Z set even while carry signals fail.
 p[11]=32-12;p[20]=28-21;p[25]=34-26
 assert len(p)==36 and 0xae8+len(p)<=0xb0f,p.hex()
 f.update((0xa24+i,v) for i,v in enumerate(bytes.fromhex("C3E80A")))
 f.update((0xae8+i,v) for i,v in enumerate(p))
 return len(p)
def run_case(image,h,fixture,model,mode):
 g=h.init(h.alloc(),model);c=h.c;pix=(c.c_uint32*(160*144))();h.pixset(g,pix);h.rgb_set(g,h.rgb)
 rb=c.create_string_buffer(image);h.load(g,rb,len(image))
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3C3FC00');boot[252:]=bytes.fromhex('3E01E050')
 bb=c.create_string_buffer(bytes(boot));h.bootload(g,bb,256);h.turbo(g,True,True)
 r=h.reg(g).contents;read=h.fn("GB_read_memory",h.U8,h.P,h.U16)
 errors=[];records=[];tx=None;state="idle";next_lba=None;commands=[];blocked=[];native_cursor_writes=[];minsp=65535
 def mem(a,n):return bytes(read(g,a+i) for i in range(n))
 def u16(a):return int.from_bytes(mem(a,2),"little")
 def state_change(new): 
  nonlocal state
  state=new
 @h.RT
 def rd(_g,a,v):
  nonlocal tx,state,next_lba
  if a==0x7f00 and tx is None:return mode
  if tx is not None:
   if a in fixture:return fixture[a]
   if a==0xbf00:
    cmd=tx["active"]
    if cmd:
     if not cmd["tx"]:errors.append(("ready before tx",r.pc));return 0
     cmd["ready"]+=1;cmd["last_ready"]+=1
     fail=0
     if cmd["command"]==0x4c:
      fail={1:1,2:9}.get(mode,0)
     elif mode==6 and len(records)==1:fail=9
     return 0 if fail==len(cmd["tx"]) else 0x40
    if state=="stop_pending":
     tx["post_ready"]+=1
     if mode in (4,8):return 0
     if tx["post_ready"]<3:return 0
     state_change("idle");next_lba=None
     return 0x40
    errors.append(("status outside approved command/poststop",state,r.pc));return 0
   if a==0xbe00:
    cmd=tx["active"]
    if cmd:
     cmd["rx"]+=1
     wire=bytes(cmd["tx"])
     wanted=bytes([255,cmd["command"]])+cmd["argument"].to_bytes(4,"big")+bytes([255]*3)
     if wire!=wanted or cmd["rx"]!=1:errors.append(("malformed packet",wire.hex()));return 1
     if cmd["command"]==0x52:
      if state!="idle":errors.append(("start while not idle",state));return 1
      state_change("reading");next_lba=int.from_bytes(wire[2:6],"big")
      return 0
     if cmd["command"]==0x4c:
      if state!="reading":errors.append(("stop without active read",state));return 1
      if mode==3:return 0xd3
      state_change("stop_pending");return 0
     errors.append(("unexpected command",cmd["command"]));return 1
    if state!="reading":errors.append(("data without stream",state,r.pc));return 0xff
    tx["data_reads"]+=1
    if tx["data_reads"]==1:
     tx["source_lba"]=next_lba
     tx["stream"]=b"" if mode==5 or mode==7 and len(records)==1 else b"\xff\xfe"+sector(next_lba)+b"\xff"
    n=tx["data_reads"]
    if n>len(tx["stream"]):return 0xff
    val=tx["stream"][n-1]
    if n==515:next_lba=(next_lba+1)&0xffffffff
    return val
   if a<0x8000 or 0xa000<=a<0xc000:errors.append(("unknown driver read",a,r.pc));return 0
  elif 0xa000<=a<0xc000:errors.append(("native external read",a,r.pc));return 0
  return v
 @h.WT
 def wr(_g,a,v):
  if tx:
   if 0xc000<=a<0xe000:
    if tx["kind"]=="read" and tx["dest"]<=a<tx["dest"]+512:tx["copy"].append((a,v))
    elif not (0xc001<=a<=0xc005 or tx["sp"]-128<=a<tx["sp"]):errors.append(("driver write escaped",a,r.pc))
    return True
   if a==0xbe00:
    if tx["active"] is None:errors.append(("unexpected tx",a,r.pc))
    else:
     tx["active"]["tx"].append(v);tx["active"]["last_ready"]=0
   elif not(a<0x8000 or 0xa000<=a<0xc000):errors.append(("unexpected external write",a,r.pc))
   blocked.append((a,v));tx["blocked"]+=1
   return False
  if 0xc001<=a<=0xc005:
   if records:errors.append(("native cursor reset after first driver return",a,r.pc))
   native_cursor_writes.append((a,v))
  if a<0x8000 or 0xa000<=a<0xc000:errors.append(("native cart write",a,r.pc));return False
  return True
 try:
  for _ in range(20):
   if r.pc==0x100:break
   h.run(g)
  assert r.pc==0x100
  h.read_cb(g,rd);h.write_cb(g,wr)
  for step in range(1,6000000):
   if r.sp>=0xc000:minsp=min(r.sp,minsp)
   if tx is not None and r.pc==tx["ret"]:
    assert tx["active"] is None and r.sp==tx["sp"]+2
    e=r.de&255
    if tx["kind"]=="read" and e==0:
     assert state=="reading" and tx["source_lba"]==tx["lba"] and tx["data_reads"]==515
     d=sector(tx["lba"]);assert tx["copy"]==[(tx["dest"]+i,b) for i,b in enumerate(d)]
     assert mem(tx["dest"],512)==d
    else:assert not tx["copy"]
    if tx["kind"]=="close" and e==0:assert state=="idle"
    cur=int.from_bytes(mem(0xc001,4),"little")
    if e==0:
     assert cur==(next_lba if state=="reading" else 0xffffffff)
    else:assert cur==0xffffffff
    for cmd in tx["commands"]:
     p=bytes(cmd["tx"]);expected=bytes([255,cmd["command"]])+cmd["argument"].to_bytes(4,"big")+bytes([255]*3)
     assert p==expected[:len(p)]
     if cmd["carry"]:
      assert cmd["e"]==255 and cmd["last_ready"]==65536
     else:assert len(p)==9 and cmd["rx"]==1
     cmd["tx"]=p.hex()
    records.append(dict(kind=tx["kind"],lba=tx["lba"],commands=tx["commands"],e=e,
      copy_writes=len(tx["copy"]),data_reads=tx["data_reads"],post_ready=tx["post_ready"],
      initial_state=tx["initial_state"],final_state=state,cursor=cur,source_lba=tx["source_lba"],
      payload_sha256=sha(mem(tx["dest"],512)) if tx["copy"] else None,
      blocked_cart_attempts=tx["blocked"],stack_balanced=True))
    tx=None
   if tx is None and r.pc in (0xe5f,0xa24):
    sp=r.sp;ret=u16(sp);kind="read" if r.pc==0xe5f else "close"
    lba=int.from_bytes(mem(sp+2,4),"little") if kind=="read" else None
    dest=u16(sp+6) if kind=="read" else None
    if kind=="read":assert u16(sp+8)==1 and 0xc010<=dest<=0xde00 and dest+512<=sp-128
    assert 0x1100<=ret<0x7f00,hex(ret)
    cur=int.from_bytes(mem(0xc001,4),"little")
    assert state in ("reading","idle") and cur==(next_lba if state=="reading" else 0xffffffff)
    tx=dict(kind=kind,lba=lba,dest=dest,sp=sp,ret=ret,active=None,commands=[],copy=[],blocked=0,
      data_reads=0,post_ready=0,source_lba=None,initial_state=state)
   if tx is not None:
    if tx["active"] and r.pc==tx["active"]["ret"]:
     tx["active"]["e"]=r.de&255;tx["active"]["carry"]=bool(r.af&0x10);tx["active"]=None
    if r.pc==0xb0f:
     assert not tx["active"]
     cmd=read(g,r.sp+2);arg=int.from_bytes(mem(r.sp+3,4),"little")
     assert cmd in (0x4c,0x52) and (cmd!=0x4c or arg==0)
     tx["active"]=dict(command=cmd,argument=arg,ret=u16(r.sp),tx=[],ready=0,last_ready=0,rx=0)
     tx["commands"].append(tx["active"])
    assert r.pc in fixture,("unknown driver PC",hex(r.pc))
   assert not errors,errors
   if tx is None and step%128==0 and mem(0xd000,4)==b"R28L":break
   h.run(g)
  else:raise AssertionError(("step budget",mode,hex(r.pc),records))
  result=mem(0xd000,16);assert result[4]==mode and result[15]==mode and result[14]==1
  assert result[12]==len(records) and result[5+result[13]-1]==0xe1
  if mode!=9:assert result[11]==1
  # CRT may initialize shadow OAM; after test once native cursor stores must be expected;
  # actual cursor checks on every entry above prove no between-call reset.
  assert native_cursor_writes[-5:]==[(0xc001,255),(0xc002,255),(0xc003,255),(0xc004,255),(0xc005,0)]
  wanted=[
   ([0,0,0,0,0],[[0x52],[],[0x4c,0x52],[0x4c,0x52],[0x4c]],"idle"),
   ([0,255],[[0x52],[0x4c]],"reading"),
   ([0,255],[[0x52],[0x4c]],"reading"),
   ([0,0xd3],[[0x52],[0x4c]],"reading"),
   ([0,255],[[0x52],[0x4c]],"stop_pending"),
   ([0xd3],[[0x52]],"reading"),
   ([0,0xd2],[[0x52],[0x4c,0x52]],"idle"),
   ([0,0xd3],[[0x52],[]],"reading"),
   ([0,255],[[0x52],[0x4c]],"stop_pending"),
   ([0],[[]],"idle"),
   ([],[],"idle"),
   ([0,0],[[0x52],[0x4c]],"idle")][mode]
  assert ([x["e"] for x in records],[[c["command"] for c in x["commands"]] for x in records],state)==wanted,(mode,records,state,wanted,result.hex())
  if mode in (4,8):assert records[-1]["post_ready"]==65536
  if mode==10:assert result[5]==0xe2 and result[12]==0
  if mode==11:assert records[0]["cursor"]==0xfffffffe and records[1]["cursor"]==0xffffffff
  return dict(model=model,mode=mode,steps=step,receipt=result.hex(),records=records,
   final_fixture_state=state,min_sp=hex(minsp),blocked_attempts=len(blocked),effective_cart_writes=0)
 finally:h.free(g);h.dealloc(g)
if __name__=="__main__":
 image=Path(sys.argv[1]).read_bytes()
 h,f=build_fixture(*sys.argv[2:5]);size=patch_ready(f)
 modes=range(12)
 models=[int(x) for x in sys.argv[5:]] or [2,517]
 out=[]
 for model in models:
  for mode in modes:
   rec=run_case(image,h,f,model,mode);out.append(rec)
   print(model,mode,rec["receipt"],rec["steps"],file=sys.stderr)
 print(json.dumps(dict(fixture_only=True,physical_access=False,physical_ready_or_busy_verified=False,
    image_sha256=sha(image),additional_candidate_bytes=size,remaining_first_candidate_range=39-size,
    results=out),indent=2))
