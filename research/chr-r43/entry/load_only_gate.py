"""R43 native callback-only test of exact owner-supplied menu mode.
Adapted from CHR-R37 replay harness; no writes reach a cartridge, no ROM output.
Usage: python load_only_gate.py '/path/to/Flashmaster Pro.gb' /path/to/libsameboy.so
"""
import ctypes as C, hashlib, json, sys
from pathlib import Path
U8=C.c_uint8; U16=C.c_uint16; P=C.c_void_p
class R(C.Structure):_fields_=[(n,U16) for n in ('af','bc','de','hl','sp','pc')]
RT=C.CFUNCTYPE(U8,P,U16,U8);WT=C.CFUNCTYPE(C.c_bool,P,U16,U8);RGB=C.CFUNCTYPE(C.c_uint32,P,U8,U8,U8)
sha=lambda b:hashlib.sha256(b).hexdigest()
rom=Path(sys.argv[1]).read_bytes();lib=Path(sys.argv[2])
assert sha(rom)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
# Recovered active Pocket Milo emulator build differs from historical R37 library.
assert sha(lib.read_bytes())=='55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d'
h=C.CDLL(str(lib))
def fn(n,r,*a):f=getattr(h,n);f.restype=r;f.argtypes=a;return f
alloc=fn('GB_alloc',P);init=fn('GB_init',P,P,C.c_int);load=fn('GB_load_rom_from_buffer',None,P,P,C.c_size_t);bootload=fn('GB_load_boot_rom_from_buffer',None,P,P,C.c_size_t);reg=fn('GB_get_registers',C.POINTER(R),P);run=fn('GB_run',C.c_uint8,P);read=fn('GB_read_memory',U8,P,U16);write=fn('GB_write_memory',None,P,U16,U8);rdset=fn('GB_set_read_memory_callback',None,P,RT);wrset=fn('GB_set_write_memory_callback',None,P,WT);free=fn('GB_free',None,P);dealloc=fn('GB_dealloc',None,P);turbo=fn('GB_set_turbo_mode',None,P,C.c_bool,C.c_bool);setpix=fn('GB_set_pixels_output',None,P,P);setrgb=fn('GB_set_rgb_encode_callback',None,P,RGB)
@RGB
def rgb(g,r,gc,b):return 0xff000000|(r<<16)|(gc<<8)|b
def run_case(model,choice,phase,err=0):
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
  assert r.pc==0x100,hex(r.pc)
  # Start exact ROM's file menu dispatcher with synthetic file record pointer,
  # returning into an address used only as endpoint sentinel.
  sp=0xdf00;end=0xc050;store(sp,end.to_bytes(2,'little')+b'\x00\xc2')
  r.sp=sp;r.pc=0x505d;r.af=r.bc=r.de=r.hl=0
  calls=[];blocked=[];unexpected=[];pcs=[];gate=None;erase_args=None
  @RT
  def rd(_g,a,v):
   if 0x505d<=a<0x50ee or 0x5111<=a<0x5216 or 0x5216<=a<0x5284 or 0x54be<=a<0x54c1:return rom[a]
   if 0xc000<=a<0xe000:return v
   if a<0x8000 or 0xa000<=a<0xc000:unexpected.append(('read',a,r.pc));return 0
   return v
  @WT
  def wr(_g,a,v):
   if 0xc000<=a<0xe000:return True
   blocked.append((a,v,r.pc));return False
  rdset(g,rd);wrset(g,wr)
  def ret(val):
   r.de=val;addr=word(r.sp);r.sp+=2;r.pc=addr
  for _ in range(1500):
   assert not unexpected and not blocked,(unexpected,blocked)
   if r.pc==end:gate='return';break
   if r.pc==0x7035:
    calls.append('menu_choice');ret(choice);continue
   if r.pc==0x5111:
    calls.append('load_entry')
    if phase=='dispatch':ret(err);continue
   if r.pc==0x54f9:
    calls.append('start_handoff');gate='handoff';break
   if r.pc==0x022e:
    calls.append('erase_entry');erase_args=[word(r.sp+i) for i in (2,4,6)]
    gate='erase';break
   if r.pc in (0x73f8,0x72b8,0x6bb4,0x084c,0x4cc4,0x5f88,0x4d02,0x20df):
    assert phase in ('erase','read_error','open_error'),phase
    calls.append(f'intercept_{r.pc:04x}')
    if r.pc==0x4cc4:
     ret(0xc300);continue
    if r.pc==0x5f88:
     ret(0xd3 if phase=='read_error' else 0);continue
    if r.pc==0x20df:
     # Mock file metadata: count of 512-byte sectors. Never execute lower code.
     store(0xc16c,b'\x40\x00')
     ret(0xd3 if phase=='open_error' else 0);continue
    ret(0);continue
   assert 0x505d<=r.pc<0x50ee or 0x5111<=r.pc<0x5284 or 0x54be<=r.pc<0x54c1,hex(r.pc)
   pcs.append(r.pc);run(g)
  else:raise AssertionError(('time cap',hex(r.pc)))
  expected='erase' if phase=='erase' else ('handoff' if phase=='dispatch' and choice==0 and not err else 'return')
  assert gate==expected,(gate,expected,calls)
  if gate=='return':
   assert r.sp==sp+2,(r.sp,sp)
   assert r.de&255==(err if phase=='dispatch' and choice<2 else 0xd3 if phase in ('read_error','open_error') else 0),(r.de,phase,choice,err)
  if choice==0xff:assert calls==['menu_choice']
  if phase!='dispatch':assert calls[0:2]==['menu_choice','load_entry']
  if gate=='erase':assert erase_args==[0,0,1],erase_args
  assert not blocked and not unexpected,(blocked,unexpected)
  return dict(model=model,choice=choice,phase=phase,injected_error=err,stop=gate,stop_pc=f'{r.pc:04x}',steps=len(pcs),calls=calls,erase_arguments=erase_args,attempted_external_stores=len(blocked),physical_access=False)
 finally:free(g);dealloc(g)
if __name__=='__main__':
 result=[]
 for model in (2,517):
  for choice,err in ((0,0),(0,0xd3),(1,0),(1,0xd3),(255,0)):
   result.append(run_case(model,choice,'dispatch',err))
  for choice in (0,1):
   for phase in ('erase','read_error','open_error'):
    result.append(run_case(model,choice,phase))
 print(json.dumps(dict(scope='Exact CPU dispatch and load prefix, modeled subroutine calls, stop before erase or handoff; never physical I/O',capture_sha256=sha(rom),sameboy_sha256=sha(lib.read_bytes()),cases=len(result),results=result),indent=2))
