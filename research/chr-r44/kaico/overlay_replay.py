"""Owner capture native stock overlay/read/restore, private callback simulation only.
No physical device I/O or firmware output. Vendor capture supplied locally and SHA pinned.
"""
import ctypes as C,sys,hashlib,json,collections
from pathlib import Path
U8=C.c_uint8; U16=C.c_uint16; P=C.c_void_p
class R(C.Structure):_fields_=[(n,U16) for n in ('af','bc','de','hl','sp','pc')]
RT=C.CFUNCTYPE(U8,P,U16,U8);WT=C.CFUNCTYPE(C.c_bool,P,U16,U8);RGB=C.CFUNCTYPE(C.c_uint32,P,U8,U8,U8)
def sha(b):return hashlib.sha256(b).hexdigest()
rom=Path(sys.argv[1]).read_bytes();lib=Path(sys.argv[2]);assert sha(rom)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd';assert sha(lib.read_bytes())=='55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d'
h=C.CDLL(str(lib));
def fn(n,r,*a):f=getattr(h,n);f.restype=r;f.argtypes=a;return f
alloc=fn('GB_alloc',P);init=fn('GB_init',P,P,C.c_int);load=fn('GB_load_rom_from_buffer',None,P,P,C.c_size_t);bootload=fn('GB_load_boot_rom_from_buffer',None,P,P,C.c_size_t);reg=fn('GB_get_registers',C.POINTER(R),P);run=fn('GB_run',C.c_uint8,P);read=fn('GB_read_memory',U8,P,U16);write=fn('GB_write_memory',None,P,U16,U8);rdset=fn('GB_set_read_memory_callback',None,P,RT);wrset=fn('GB_set_write_memory_callback',None,P,WT);free=fn('GB_free',None,P);dealloc=fn('GB_dealloc',None,P);turbo=fn('GB_set_turbo_mode',None,P,C.c_bool,C.c_bool);setpix=fn('GB_set_pixels_output',None,P,P);setrgb=fn('GB_set_rgb_encode_callback',None,P,RGB)
@RGB
def rgb(g,r,gc,b):return 0xff000000|(r<<16)|(gc<<8)|b
BASE=0x11220
payload=bytes((n*37+(n>>9)*13+(n>>8))&255 for n in range(32768))
def testcase(model,case,length=64,fault=0):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 def store(a,b):
  for i,v in enumerate(b):write(g,a+i,v)
 def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
 def word(a):return int.from_bytes(mem(a,2),'little')
 try:
  for _ in range(20):
   if r.pc==0x100:break
   run(g)
  assert r.pc==0x100
  sp=0xdf00;end=0xc200;store(sp,end.to_bytes(2,'little')+b'\x00\xc3')
  store(0xc14c,b'\x80');store(0xc125,b'\xff'*4+b'\x00');store(0xc16c,b'\x00'*4)
  r.sp=sp;r.pc=0x4c4c;r.af=r.bc=r.de=r.hl=0
  external=collections.Counter();pcs=collections.Counter();selector=None;bank=None;cart=[];writes=[];restored={};staging={};logical={};unknown=[];s213=rom[0x213];opened=[];chunks=[];sd_calls=[];active=None;stream=b'';idx=0
  code=((0x219,0x22e),(0x246,0x249),(0x267,0x26a),(0x29a,0x2ca),(0x3ae,0x453),(0x56b,0x57e),(0x59c,0x5a7),(0x5e1,0x5f2),(0xf54,0x1017),(0x1246,0x1342),(0x1401,0x143c),(0x23a5,0x25a9),(0x4c4c,0x4cc4))
  def allowed(a):return any(lo<=a<hi for lo,hi in code)
  @RT
  def rd(_g,a,v):
   nonlocal stream,idx
   if a==0x203:return 1
   if a==0x213:return s213
   if allowed(a):return logical.get(a,rom[a])
   if a==0xbf00:return 0xc0
   if a==0xbe00:
    if active is not None:
     active['rx']+=1
     if active['rx']!=1:unknown.append(('response count',r.pc));return 1
     expected=b'\xff'+bytes([active['cmd']])+active['arg'].to_bytes(4,'big')+b'\xff'*3
     if bytes(active['tx'])!=expected:unknown.append(('packet mismatch',r.pc));return 1
     if active['cmd']==0x52:
      if fault==1:return 1
      stream=b''.join(b'\xff\xfe'+payload[n*512:(n+1)*512]+b'\xff\xff' for n in range(20 if fault==2 else 64));idx=0
     return 0
    if idx>=len(stream):
     if fault==2: return 0xff
     unknown.append(('stream exhausted',r.pc));return 0xff
    b=stream[idx];idx+=1;return b
   if 0xa000<=a<0xb000:
    if (bank,a) not in staging:unknown.append(('unstaged read',bank,a,r.pc));return 0
    return staging[(bank,a)]
   if a<0x8000 or 0xa000<=a<0xc000:unknown.append(('read',a,r.pc));return 0
   return v
  @WT
  def wr(_g,a,v):
   nonlocal selector,bank,s213
   if 0xc000<=a<0xe000:return True
   external['all']+=1
   if a==0xbf00:selector=v;cart.append([a,v]);return False
   if a==0xbf80:
    if selector==5:bank=v
    cart.append([a,v]);return False
   if a==0xbe00:
    external['command_data']+=1
    if active is None:unknown.append(('unsolicited command',r.pc))
    else:active['tx'].append(v)
    return False
   if a==0x213:external['shadow']+=1;s213=v;logical[a]=v;return False
   if 0xa000<=a<0xb000:
    if bank not in range(8,16) or (bank,a) in staging:unknown.append(('unexpected staging',bank,a,r.pc))
    staging[(bank,a)]=v;writes.append([bank,a]);return False
   if a==0x201 or 0x800<=a<0x8000:
    if not 0x29a<=r.pc<0x2ca:unknown.append(('unexpected restore',a,r.pc))
    external['restore']+=1;logical[a]=v;restored[a]=v;return False
   unknown.append(('write',a,r.pc));return False
  rdset(g,rd);wrset(g,wr)
  def ret(val):
   r.de=val;addr=word(r.sp);r.sp+=2;r.pc=addr
  for step in range(3000000):
   assert not unknown,unknown[:10]
   if r.pc==end or r.pc==0x4b34:break
   if r.pc==0x2664:
    path=word(r.sp+2);arg=word(r.sp+4);mode=word(r.sp+6)
    assert path==0x4cb3 and arg==0xc300 and mode==0
    opened.append({'mode':mode,'path':rom[path:path+17].split(b'\0')[0].decode('ascii')})
    if case=='missing':ret(0xf0);continue
    if case=='open_fault':ret(0xd3);continue
    store(0xc16c,length.to_bytes(2,'little')+b'\x00\x00');store(0xc164,BASE.to_bytes(4,'little'));ret(0);continue
   if r.pc==0x23a5:
    chunks.append({'dest':word(r.sp+2),'count':word(r.sp+4),'mode':read(g,r.sp+6),'bank':bank,'file_remaining':word(0xc16c)})
   if active is not None and r.pc==active['ret']:
    active['result']=r.de&255;active=None
   if r.pc==0xf54:
    assert active is None
    active=dict(cmd=read(g,r.sp+2),arg=int.from_bytes(mem(r.sp+3,4),'little'),ret=word(r.sp),tx=[],rx=0);sd_calls.append(active)
   assert allowed(r.pc),(hex(r.pc),case,model)
   pcs[r.pc]+=1;run(g)
  else:raise AssertionError(('time cap',hex(r.pc)))
  assert not unknown,unknown
  assert all(c['mode']==1 and c['dest']==0xa000 and c['count']==8 and c['bank']==8+i for i,c in enumerate(chunks)),chunks
  assert len(opened)==1
  for c in sd_calls:c['tx']=bytes(c['tx']).hex()
  if case in ('success','excess'):
   assert r.pc==0x4b34 and r.sp==0xdff0,(hex(r.pc),hex(r.sp),r.de,step)
   assert len(chunks)==8 and len(staging)==32768 and len(restored)==30721 and restored[0x201]==1
   got=bytes(staging[(8+n//4096,0xa000+n%4096)] for n in range(32768));assert got==payload
   gotr=bytes(restored[n] for n in range(0x800,0x8000));assert gotr==payload[0x800:]
   assert len(sd_calls)==1 and sd_calls[0]['cmd']==0x52 and sd_calls[0]['arg']==BASE
   assert word(0xc16c)==length-64 and int.from_bytes(mem(0xc125,4),'little')==BASE+64
  else:
   assert r.pc==end and r.sp==sp+2,(hex(r.pc),r.de,case)
   expected={'missing':0,'open_fault':0xd3,'short':0xf3,'bad_command':0xd2,'token_timeout':0xd3}[case]
   assert r.de&255==expected,(case,r.de,expected)
   assert not restored
   if case=='short':assert len(staging)==(length//8)*4096,(len(staging),length)
   elif case=='token_timeout':
    assert len(staging)==20*512,(len(staging),r.de)
    assert int.from_bytes(mem(0xc125,4),'little')==BASE+24 and word(0xc16c)==40
   else:assert not staging
  assert external['all']==len(cart)+len(writes)+external['command_data']+external['restore']+external['shadow']
  return dict(model=model,case=case,file_sector_count=length,stop_pc=hex(r.pc),status=r.de&255,executed_steps=sum(pcs.values()),open=opened,read_chunks=chunks,sd_commands=sd_calls,staging_bytes=len(staging),restore_bytes=len(restored),staging_sha256=sha(bytes(staging[k] for k in sorted(staging))),restore_sha256=sha(bytes(restored[k] for k in sorted(restored) if k>=0x800)),final_file_remaining=word(0xc16c),final_cursor=int.from_bytes(mem(0xc125,4),'little'),blocked_cart_selector_writes=len(cart),blocked_window_writes=len(writes),blocked_distinct_logical_addresses=len(logical),blocked_all_external_store_attempts=external['all'],blocked_command_data_stores=external['command_data'],blocked_shadow_stores=external['shadow'],blocked_restore_stores=external['restore'],physical_access=False)
 finally:free(g);dealloc(g)
if __name__=='__main__':
 import binascii
 wrong_crc_sectors=sum(binascii.crc_hqx(payload[n*512:(n+1)*512],0)!=0xffff for n in range(64))
 assert wrong_crc_sectors==64
 result=[]
 for model in (2,517):
  for case,length,fault in [('success',64,0),('missing',64,0),('open_fault',64,0),('short',63,0),('short',7,0),('bad_command',64,1),('excess',65,0),('token_timeout',64,2)]:
   result.append(testcase(model,case,length,fault))
 print(json.dumps({'scope':'Actual stock overlay controller, modeled file-open state and SD wire, every cart effect intercepted; no hardware I/O','capture_sha256':sha(rom),'sameboy_sha256':sha(lib.read_bytes()),'cases':len(result),'fixture_wrong_crc16_sectors':wrong_crc_sectors,'results':result},indent=2))
