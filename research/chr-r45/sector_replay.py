"""Offline exact capture native read with synthetic peripheral; no device access."""
import ctypes as C,sys,hashlib,json,collections
from pathlib import Path
U8=C.c_uint8;U16=C.c_uint16;P=C.c_void_p
class R(C.Structure):_fields_=[(n,U16) for n in ('af','bc','de','hl','sp','pc')]
RT=C.CFUNCTYPE(U8,P,U16,U8);WT=C.CFUNCTYPE(C.c_bool,P,U16,U8);RGB=C.CFUNCTYPE(C.c_uint32,P,U8,U8,U8)
def sha(b):return hashlib.sha256(b).hexdigest()
adapted='--adapted' in sys.argv;rom=Path(sys.argv[1]).read_bytes();lib=Path(sys.argv[2]);assert sha(rom)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd';assert sha(lib.read_bytes())=='55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d'
assert not adapted, "R45 executes original capture only"
patch={}
h=C.CDLL(str(lib))
def fn(n,r,*a):f=getattr(h,n);f.restype=r;f.argtypes=a;return f
alloc=fn('GB_alloc',P);init=fn('GB_init',P,P,C.c_int);load=fn('GB_load_rom_from_buffer',None,P,P,C.c_size_t);bootload=fn('GB_load_boot_rom_from_buffer',None,P,P,C.c_size_t);reg=fn('GB_get_registers',C.POINTER(R),P);run=fn('GB_run',C.c_uint8,P);read=fn('GB_read_memory',U8,P,U16);write=fn('GB_write_memory',None,P,U16,U8);rdset=fn('GB_set_read_memory_callback',None,P,RT);wrset=fn('GB_set_write_memory_callback',None,P,WT);free=fn('GB_free',None,P);dealloc=fn('GB_dealloc',None,P);turbo=fn('GB_set_turbo_mode',None,P,C.c_bool,C.c_bool);setpix=fn('GB_set_pixels_output',None,P,P);setrgb=fn('GB_set_rgb_encode_callback',None,P,RGB)
@RGB
def rgb(g,r,gc,b):return 0xff000000|(r<<16)|(gc<<8)|b
def replay(model,lba,fault):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
 try:
  for _ in range(20):
   if r.pc==0x100:break
   run(g)
  assert r.pc==0x100
  sp=0xdf00;dst=0xc400;ret=0xc200
  for i,w in enumerate((ret,lba&65535,lba>>16,dst,1)):
   write(g,sp+2*i,w&255);write(g,sp+2*i+1,w>>8)
  for i in range(1024):write(g,dst+i,0x5a)
  write(g,dst-1,0xa5)
  for i in range(4):write(g,0xc125+i,255)
  write(g,0xc129,0)
  r.sp=sp;r.pc=0x1283;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
  active=None;commands=[];stream=b'';nread=0;blocked=[];errors=[];written=[];pcs=collections.Counter();bus_reads=collections.Counter();copy_pcs=collections.Counter();s213=rom[0x213];s203=1
  code=((0x219,0x22e),(0x3ae,0x453),(0xf54,0x1017),(0x1246,0x1343),(0x1401,0x143c))
  payload=bytes((n*3+lba)&255 for n in range(512))
  def allowed(a):return a in patch or any(lo<=a<hi for lo,hi in code)
  @RT
  def rd(_g,a,v):
   nonlocal stream,nread
   if a==0x203:return s203
   if a==0x213:return s213
   if a in patch:return patch[a]
   if allowed(a):return rom[a]
   if a in (0xbf00,0xbe00):bus_reads[(a,r.pc)]+=1
   if a==0xbf00:
    if active is not None:
     active['ready']+=1;active['last_ready']+=1
     if fault=='tx_timeout' and len(active['tx'])==1 or fault=='rx_timeout' and len(active['tx'])==9:return 0
    return 0x40
   if a==0xbe00:
    if active is not None:
     active['rx']+=1;p=bytes(active['tx'])
     if active['rx']==1:
      expected=b'\xff'+bytes([active['command']])+active['arg'].to_bytes(4,'big')+b'\xff'*3
      if p!=expected:errors.append(('packet',p.hex(),expected.hex(),r.pc));return 1
      if active['command']==0x52:
       if fault=='bad_status':return 1
       stream=b'' if fault=='token_timeout' else b'\xff\xfe'+payload+b'\xff\xff'
      return 0
     errors.append(('unexpected command read',active['rx'],hex(r.pc)));return 1
    nread+=1;return stream[nread-1] if nread<=len(stream) else 255
   if a<0x8000 or 0xa000<=a<0xc000:errors.append(('unapproved read',hex(a),hex(r.pc)));return 0
   return v
  @WT
  def wr(_g,a,v):
   nonlocal s213
   if 0xc000<=a<0xe000:
    if dst-1<=a<dst+1024:written.append((a,v));copy_pcs[r.pc]+=1
    elif not(0xc125<=a<=0xc129 or sp-128<=a<=sp+10):errors.append(('escaped WRAM',hex(a),hex(r.pc)))
    return True
   blocked.append((a,v,r.pc))
   if a==0x213:s213=v
   elif a==0xbe00:
    if active is None:errors.append(('unsolicited tx',hex(r.pc)))
    else:active['tx'].append(v);active['last_ready']=0
   elif a not in [0xbf00,0xbf80]:errors.append(('unapproved write',hex(a),hex(r.pc)))
   return False
  rdset(g,rd);wrset(g,wr)
  for step in range(2000000):
   if r.pc==ret:break
   assert not errors,errors[:10]
   if active is not None and r.pc==active['ret']:
    active['status']=r.de&255;active=None
   if r.pc==0xf54:
    assert active is None
    cmd=read(g,r.sp+2);arg=int.from_bytes(mem(r.sp+3,4),'little');active=dict(command=cmd,arg=arg,ret=int.from_bytes(mem(r.sp,2),'little'),tx=[],rx=0,ready=0,last_ready=0);commands.append(active)
   assert allowed(r.pc),hex(r.pc)
   pcs[r.pc]+=1;run(g)
  else:raise AssertionError(('time cap',hex(r.pc)))
  assert not errors,errors
  assert r.sp==sp+2 and active is None,(hex(r.sp),hex(sp),active)
  status=r.de&255;cursor=int.from_bytes(mem(0xc125,4),'little');buf=mem(dst,512)
  assert read(g,dst-1)==0xa5 and mem(dst+512,512)==b'\x5a'*512
  assert len(commands)==1 and commands[0]['command']==0x52 and commands[0]['arg']==lba
  if fault is None: assert status==0 and cursor==lba+1 and buf==payload and written==[(dst+i,v) for i,v in enumerate(payload)],(status,cursor,len(written),nread)
  else:assert status in [0xd2,0xd3] and cursor==(lba+1 if fault=='token_timeout' and not adapted else 0xffffffff) and buf==b'\x5a'*512 and not written,(status,cursor,len(written),nread)
  for cmd in commands:cmd['tx']=bytes(cmd['tx']).hex()
  return dict(model=model,lba=lba,fault=fault,status=status,cursor=cursor,commands=commands,payload_sha256=sha(buf),copy_writes=len(written),stream_reads=nread,steps=step,blocked_by_address={f'{k:04x}':v for k,v in collections.Counter(a for a,b,p in blocked).items()},effective_cart_writes=0,stack_balanced=True,guards=True,distinct_pc=len(pcs),copy_pc={f"{k:04x}":v for k,v in copy_pcs.items()},bus_read_sites={f"{a:04x}@{pc:04x}":v for (a,pc),v in bus_reads.items()},external_store_trace=[[f"{a:04x}",f"{v:02x}",f"{pc:04x}"] for a,v,pc in blocked])
 finally:free(g);dealloc(g)
if __name__=='__main__':
 out=[]
 for model in (2,517):
  for lba in (0,12345,0x12345678):
   for fault in (None,'bad_status','token_timeout','tx_timeout','rx_timeout') if adapted else (None,'bad_status','token_timeout'):
    rec=replay(model,lba,fault);out.append(rec);print(rec,file=sys.stderr)
 print(json.dumps(dict(mode='adapted R25/R28 capture native CPU emulation' if adapted else 'exact captured ROM native CPU emulation; synthetic status and data',physical_access=False,rom_sha256=sha(rom),emulator_sha256=sha(lib.read_bytes()),results=out),indent=2))
