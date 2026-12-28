"""Owner capture native stock mount/scanner/materializer, private callback simulation only.
No physical device I/O or firmware output. Vendor capture supplied locally and SHA pinned.
"""
import ctypes as C,sys,hashlib,json,collections
from pathlib import Path
U8=C.c_uint8; U16=C.c_uint16; P=C.c_void_p
class R(C.Structure):_fields_=[(n,U16) for n in ('af','bc','de','hl','sp','pc')]
RT=C.CFUNCTYPE(U8,P,U16,U8);WT=C.CFUNCTYPE(C.c_bool,P,U16,U8);RGB=C.CFUNCTYPE(C.c_uint32,P,U8,U8,U8)
def sha(b):return hashlib.sha256(b).hexdigest()
rom=Path(sys.argv[1]).read_bytes();lib=Path(sys.argv[2]);assert sha(rom)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd';assert sha(lib.read_bytes())=='314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c'
h=C.CDLL(str(lib));
def fn(n,r,*a):f=getattr(h,n);f.restype=r;f.argtypes=a;return f
alloc=fn('GB_alloc',P);init=fn('GB_init',P,P,C.c_int);load=fn('GB_load_rom_from_buffer',None,P,P,C.c_size_t);bootload=fn('GB_load_boot_rom_from_buffer',None,P,P,C.c_size_t);reg=fn('GB_get_registers',C.POINTER(R),P);run=fn('GB_run',C.c_uint8,P);read=fn('GB_read_memory',U8,P,U16);write=fn('GB_write_memory',None,P,U16,U8);rdset=fn('GB_set_read_memory_callback',None,P,RT);wrset=fn('GB_set_write_memory_callback',None,P,WT);free=fn('GB_free',None,P);dealloc=fn('GB_dealloc',None,P);turbo=fn('GB_set_turbo_mode',None,P,C.c_bool,C.c_bool);setpix=fn('GB_set_pixels_output',None,P,P);setrgb=fn('GB_set_rgb_encode_callback',None,P,RGB)
@RGB
def rgb(g,r,gc,b):return 0xff000000|(r<<16)|(gc<<8)|b
def test(model,case):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 def store(a,b):
  for i,v in enumerate(b):write(g,a+i,v)
 selector=None;bank=None;cart=[];writes=[]; reads=[];pcs=[];mirror={};logical={};unknown=[]
 if case=='warm':logical[0x200]=0xa5
 if case=='handoff':store(0xdf00,b'\x00\x00\x04');r.sp=0xdf00;r.pc=0x240
 elif case=='overlay':r.pc=0x267
 else:r.pc=0x280;r.af=0x1100
 def staged(bk,offset):return ((bk*37)^(offset>>8)^offset)&255
 @RT
 def rd(_g,a,v):
  if a<0x8000:return logical.get(a,rom[a])
  if 0xa000<=a<0xb000 and case=='overlay':
   reads.append([bank,a]);return staged(bank,a-0xa000)
  if 0xa000<=a<0xc000:unknown.append(['read',a,r.pc]);return 0
  return v
 @WT
 def wr(_g,a,v):
  nonlocal selector,bank
  if a==0xbf00:selector=v;cart.append([a,v]);return False
  if a==0xbf80:
   if selector==5:bank=v
   cart.append([a,v]);return False
  if case=='cold' and 0xa000<=a<0xb000:
   mirror[(bank,a)]=v;return False
  if a<0x8000:
   logical[a]=v;return False
  if 0xa000<=a<0xc000:unknown.append(['write',a,r.pc]);return False
  writes.append(a);return True
 rdset(g,rd);wrset(g,wr)
 end=0x100 if case=='handoff' else 0x4b34
 for _ in range(400000):
  if r.pc==end:break
  assert not unknown,unknown
  pc=r.pc;pcs.append(pc);run(g)
 else:raise AssertionError(('time cap',hex(r.pc)))
 assert not unknown
 if case=='cold':
  assert len(mirror)==32768 and set(b for b,a in mirror)==set(range(0x18,0x20))
  assert all(mirror[(0x18+i//4096,0xa000+i%4096)]==rom[i] for i in range(32768))
  assert logical=={0x200:0xa5,0x212:0x11},logical
 elif case=='warm':assert not mirror and not cart and logical=={0x200:0xa5}
 elif case=='overlay':
  assert len(reads)==30720 and len(logical)==30721 and logical[0x201]==1
  assert all(logical[i]==staged(8+i//4096,i%4096) for i in range(0x800,0x8000))
  assert r.sp==0xdff0
 elif case=='handoff':
  assert bytes(read(g,a) for a in range(0xc000,0xc100))==rom[0x5d1:0x6d1]
  assert cart==[[0xbf00,7],[0xbf80,12]],cart
  assert (r.af>>8)==0x11
  assert logical=={0:0,0x2100:0,0x3000:0,0x4000:0,0x6000:0,0x2000:1}
 out=dict(model=model,case=case,stop_pc=hex(r.pc),stock_cpu_steps=len(pcs),pc_min=hex(min(pcs)),pc_max=hex(max(pcs)),modeled_selector_stores=cart,modeled_mirror_payload_writes=len(mirror),modeled_logical_rom_writes=len(logical)-(case=='warm'),modeled_window_reads=len(reads),actual_cartridge_writes=0,physical_access=False)
 free(g);dealloc(g);return out
print(json.dumps(dict(scope='exact captured CPU paths; all non-WRAM cartridge effects blocked; cart decode is explicitly modeled',capture_sha256=sha(rom),sameboy_sha256=sha(lib.read_bytes()),results=[test(m,c) for m in (2,517) for c in ('cold','warm','overlay','handoff')]),indent=2))
