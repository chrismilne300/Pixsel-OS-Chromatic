"""Offline reuse of R45 exact-capture CPU bindings with modeled SD init responses.
No cart/USB/SD device calls, no ROM output. Every cartridge-space store is blocked.
Usage: python init_replay.py OWNER_CAPTURE.gb PINNED_SAMEBOY.so R45_SECTOR_REPLAY.py
"""
import runpy,sys,hashlib,collections,binascii
from pathlib import Path

assert len(sys.argv)==4
source=Path(sys.argv[3])
raw=source.read_bytes()
git_blob=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
# Exact prior source (fetched at CHR-R47 base); verified in caller from Git metadata.
if git_blob(raw)!= 'a326c17926b8596c017810314d9b15d97a2b4b15' and git_blob(raw[:-1])=='a326c17926b8596c017810314d9b15d97a2b4b15':raw=raw[:-1]
assert git_blob(raw)=='a326c17926b8596c017810314d9b15d97a2b4b15'
adapted_source=raw.replace(b'55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d',b'b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245')
scope={'__name__':'reuse_r45'}
exec(compile(adapted_source,str(source),'exec'),scope)
globals().update({k:v for k,v in scope.items() if not k.startswith('__')})
assert not adapted
# Scope contains no physical transport API.

def crc7(packet):
 c=0
 for b in packet:
  for _ in range(8):
   c <<= 1
   if (b^c)&0x80:c ^= 9
   b=(b<<1)&255
   c &= 0x7f
 return (c<<1)|1
assert crc7(bytes([0x40,0,0,0,0]))==0x95
assert crc7(bytes([0x48,0,0,1,0xaa]))==0x87

def init_case(model,kind,first_lba=None):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
 try:
  for _ in range(20):
   if r.pc==0x100:break
   run(g)
  assert r.pc==0x100
  sp=0xdf00;ret=0xc200;dst=0xc400
  def start(pc):
   words=(ret,first_lba&65535,first_lba>>16,dst,1) if pc==0x1283 else (ret,)
   for i,w in enumerate(words):
    write(g,sp+2*i,w&255);write(g,sp+2*i+1,w>>8)
   r.sp=sp;r.pc=pc;r.af=0;r.bc=0;r.de=0;r.hl=0
  for i in range(4):write(g,0xc125+i,255)
  if kind=='stale':write(g,0xc125,0)
  write(g,0xc129,0x5a)
  for i in range(1024):write(g,dst+i,0x5a)
  write(g,dst-1,0xa5)
  s213=0x7f;s203=0xff;commands=[];errors=[];stores=[];code=((0x216,0x22e),(0x3a0,0x453),(0xd61,0x1342),(0x1401,0x143c),(0x14ba,0x1505))
  active=None;outside=[];ocr=[];stream=collections.deque();ready=0;phase='enable';init_state=None;init_commands=None;copied=[]
  payload=bytes((n*3+first_lba)&255 for n in range(512)) if first_lba is not None else b''
  status=None;stop=False
  def allowed(a):return any(lo<=a<hi for lo,hi in code)
  def response(cmd):
   if cmd==0x40:return 0 if kind=='reset_reject' else 1
   if cmd==0x48:return 5 if kind in ('legacy','legacy_mmc') else (0xff if kind=='cmd8_timeout' else 1)
   if cmd==0x77:return 1
   if cmd==0x69:return 1 if kind=='legacy_mmc' else 0
   if cmd==0x41:return 0
   if cmd==0x7a:return 1 if kind=='ocr_invalid_reply' else 0
   if cmd==0x4c:return 0xff if kind=='stale' else 0
   if cmd==0x52:return 0
   errors.append(('unexpected command',cmd));return 0xff
  @RT
  def rd(_g,a,v):
   nonlocal ready
   if a==0x203:return s203
   if a==0x213:return s213
   if allowed(a):return rom[a]
   if a==0xbf00:
    ready+=1
    return 0 if kind=='stuck_ready' else 0x40
   if a==0xbe00:
    if active is not None:
     active['reads']+=1
     return response(active['command']) if len(active['tx'])>=9 else 0xff
    return ocr.pop(0) if ocr else (stream.popleft() if stream else 255)
   if a<0x8000 or 0xa000<=a<0xc000:errors.append(('unexpected read',hex(a),hex(r.pc)));return 0
   return v
  @WT
  def wr(_g,a,v):
   nonlocal s203,s213
   if 0xc000<=a<0xe000:
    if phase=='read' and dst<=a<dst+512:copied.append((a,v))
    elif not (0xc125<=a<=0xc129 or sp-128<=a<=sp+10):errors.append(('unexpected WRAM',hex(a),hex(r.pc)))
    return True
   stores.append((a,v,r.pc))
   if a==0x213:s213=v
   elif a==0x203:s203=v
   elif a==0xbe00:
    if active is None:outside.append(v)
    else:active['tx'].append(v)
   elif a not in (0xbf00,0xbf80):errors.append(('unexpected store',hex(a),hex(r.pc)))
   return False
  rdset(g,rd);wrset(g,wr)
  start(0x216);executed_steps=0
  for n in range(2500000):
   assert not errors,errors[:10]
   if kind=='stuck_ready' and ready>=512:
    stop=True
    break
   if active is not None and r.pc==active['ret']:
    active['status']=r.de&255
    packet=bytes(active['tx'])
    cmd=active['command'];arg=active['arg'];head=bytes([cmd])+arg.to_bytes(4,'big')
    assert packet[:9]== b'\xff'+head+bytes([crc7(head) if active['entry']==0x0dbb else 0xff])+b'\xff\xff',(kind,cmd,arg,packet[:9].hex(),crc7(head))
    assert set(packet[9:])<={255}
    if cmd==0x7a:ocr[:]=[0 if kind=='sdsc' else 0x40,0,0,0]
    if cmd==0x52:stream=collections.deque(b'\xff\xfe'+payload+binascii.crc_hqx(payload,0).to_bytes(2,'big'))
    active=None
   if r.pc==ret:
    assert r.sp==sp+2
    if phase=='enable':
     assert [(a,v) for a,v,p in stores]==[(0xbf00,2),(0xbf80,2),(0x213,2)]
     assert s213==2
     phase='init';start(0x1017);continue
    status=r.de&255
    if phase=='init' and first_lba is not None:
     assert status==0
     init_state=(status,s203,s213,int.from_bytes(mem(0xc125,4),'little'),read(g,0xc129))
     init_commands=[c['command'] for c in commands]
     assert init_state==(0,3 if kind=='sdhc' else 2 if kind=='sdsc' else 0,3 if kind.startswith('legacy') else 1,1,1)
     phase='read';start(0x1283);continue
    break
   if r.pc in (0x0dbb,0xf54):
    assert active is None
    cmd=read(g,r.sp+2);arg=int.from_bytes(mem(r.sp+3,4),'little')
    active=dict(command=cmd,arg=arg,ret=int.from_bytes(mem(r.sp,2),'little'),entry=r.pc,tx=[],reads=0);commands.append(active)
   assert allowed(r.pc),hex(r.pc)
   run(g);executed_steps+=1
  else:raise AssertionError(('outer instruction cap',hex(r.pc)))
  assert not errors,errors
  cursor=int.from_bytes(mem(0xc125,4),'little');mode=read(g,0xc129)
  expected={
      'sdhc':(0,3,[0x40,0x48,0x77,0x69,0x7a]),
      'sdsc':(0,2,[0x40,0x48,0x77,0x69,0x7a]),
      'legacy':(0,0,[0x40,0x48,0x77,0x69,0x77,0x69]),
      'legacy_mmc':(0,0,[0x40,0x48,0x77,0x69,0x41]),
      'reset_reject':(0xc0,0,[0x40,0x40]),
      'cmd8_timeout':(0xc1,0,[0x40,0x48]),
      'ocr_invalid_reply':(0,3,[0x40,0x48,0x77,0x69,0x7a]),
      'stale':(0,3,[0x4c,0x40,0x48,0x77,0x69,0x7a]),
  }
  if first_lba is not None:
   got=mem(dst,512);assert read(g,dst-1)==0xa5 and mem(dst+512,512)==bytes([0x5a])*512
   assert init_commands==expected[kind][2]
   assert (s203,mode,cursor)==(expected[kind][1],1,first_lba+1)
   if first_lba==1:
    assert status==0xd3 and not copied and got==bytes([0x5a])*512
    assert [c['command'] for c in commands]==init_commands
   else:
    assert status==0 and got==payload and copied==[(dst+i,x) for i,x in enumerate(payload)]
    assert [c['command'] for c in commands]==init_commands+[0x4c,0x52]
    assert commands[-1]['arg']==first_lba*(1 if s203&1 else 512)
    assert len(stream)==1
  elif not stop:
   want,flags,cmds=expected[kind]
   assert (status,s203,[c['command'] for c in commands])==(want,flags,cmds), (kind,status,s203,[c['command'] for c in commands])
   if status==0:assert (cursor,mode,s213)==(1,1,3 if kind in ('legacy','legacy_mmc') else 1),(kind,cursor,mode,s213)
   else:assert mode==0
  else:assert kind=='stuck_ready' and status is None and phase=='init' and not commands and ready==512
  for c in commands:
   c['tx_first_9']=bytes(c['tx'][:9]).hex();c['tx_count']=len(c.pop('tx'))
  return dict(model=model,fixture=kind,status=status,stop_at_model_ready_cap=stop,terminal_pc=hex(r.pc),steps=executed_steps,sd_flags=s203,shadow=s213,cursor=cursor,mode=mode,commands=commands,controller_enable_store_trace=[[hex(a),hex(v),hex(pc)] for a,v,pc in stores[:3]],blocked_by_address={hex(a):count for a,count in collections.Counter(a for a,v,p in stores).items()},effective_cart_writes=0,outside_command_dummy_tx_count=len(outside),ready_polls=ready,first_lba=first_lba,initialization_state=init_state,copy_writes=len(copied),payload_sha256=sha(mem(dst,512)) if first_lba is not None else None,wire_tail_remaining=len(stream))
 finally:free(g);dealloc(g)
if __name__=='__main__':
 cases=[]
 for model in (2,517):
  for kind in ('sdhc','sdsc','legacy','legacy_mmc','reset_reject','cmd8_timeout','ocr_invalid_reply','stale','stuck_ready'):
   row=init_case(model,kind);cases.append(row);print(row,file=sys.stderr)
  for kind,lba in (('sdhc',0),('sdsc',0),('legacy',0),('legacy_mmc',0),('sdhc',7),('sdsc',7),('sdhc',1)):
   row=init_case(model,kind,lba);cases.append(row);print(row,file=sys.stderr)
 print(json.dumps(dict(mode='exact capture CPU; modeled SPI init and intercepted cartridge stores; no physical access',physical_access=False,rom_sha256=sha(rom),emulator_sha256=sha(lib.read_bytes()),results=cases),indent=2))
