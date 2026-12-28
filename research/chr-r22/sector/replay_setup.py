#!/usr/bin/env python3
"""Restricted SameBoy CPU replay of exact owner-supplied token helper.
Only scripted tokens; all non-WRAM CPU writes blocked. Not a hardware driver."""
import ctypes as c,hashlib,json,sys,zipfile
from pathlib import Path
from collections import Counter
a=Path(sys.argv[1]);lp=Path(sys.argv[2])
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(a.read_bytes())=="c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455"
with zipfile.ZipFile(a) as z:rom=z.read("EDGB/GBOS.GB")
assert len(rom)==32768 and sha(rom)=="a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae"
assert sha(lp.read_bytes())=="314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c"
lib=c.CDLL(str(lp));P=c.c_void_p;U8=c.c_uint8;U16=c.c_uint16
class Reg(c.Structure):_fields_=[(r,U16) for r in ("af","bc","de","hl","sp","pc")]
def fn(n,r,*args):
 f=getattr(lib,n);f.restype=r;f.argtypes=args;return f
alloc=fn("GB_alloc",P);init=fn("GB_init",P,P,c.c_int)
load=fn("GB_load_rom_from_buffer",None,P,P,c.c_size_t)
bootload=fn("GB_load_boot_rom_from_buffer",None,P,P,c.c_size_t)
run=fn("GB_run",c.c_uint,P);reg=fn("GB_get_registers",c.POINTER(Reg),P)
write=fn("GB_write_memory",None,P,U16,U8)
free=fn("GB_free",None,P);dealloc=fn("GB_dealloc",None,P)
RT=c.CFUNCTYPE(U8,P,U16,U8);WT=c.CFUNCTYPE(c.c_bool,P,U16,U8)
read_cb=fn("GB_set_read_memory_callback",None,P,RT)
write_cb=fn("GB_set_write_memory_callback",None,P,WT)
turbo=fn("GB_set_turbo_mode",None,P,c.c_bool,c.c_bool)
RGB=c.CFUNCTYPE(c.c_uint32,P,U8,U8,U8)
@RGB
def rgb(_g,r,g,b):return (r<<16)|(g<<8)|b
rgb_set=fn("GB_set_rgb_encode_callback",None,P,RGB)
pixset=fn("GB_set_pixels_output",None,P,P)
def trial(token_at):
 g=init(alloc(),2)
 pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
 blank=c.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex("F3 C3 FC 00");boot[252:]=bytes.fromhex("3E 01 E0 50")
 buf=c.create_string_buffer(bytes(boot));bootload(g,buf,256);turbo(g,True,True)
 r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 for adr,val in [(0xcffe,0),(0xcfff,0xc1),(0xd000,0),(0xd001,0xc2)]:write(g,adr,val)
 r.sp=0xcffe;r.pc=0x417;r.bc=0x1234;r.de=0x5678;r.hl=0x9abc;r.af=0
 reads=0;attempts=Counter();unexpected=[]
 @RT
 def rd(_g,a,v):
  nonlocal reads
  if 0x40b<=a<0x430 or a==0x213:return rom[a]
  if a==0xbe00:
   reads+=1;return 0xfe if token_at==reads else 0xff
  if a<0x8000 or 0xa000<=a<0xc000:
   unexpected.append(a);return 0
  return v
 @WT
 def wr(_g,a,v):
  if 0xc000<=a<0xe000:return True
  attempts["cart" if a<0x8000 or 0xa000<=a<0xc000 else "other"]+=1;return False
 read_cb(g,rd);write_cb(g,wr);pcs=Counter()
 for steps in range(1,400000):
  if r.pc in (0xc100,0xc200):break
  assert 0x40b<=r.pc<0x430,hex(r.pc)
  pcs[r.pc]+=1;run(g)
 assert not unexpected and r.pc in (0xc100,0xc200),(unexpected,hex(r.pc),steps)
 got=dict(token_arrival=token_at,token_reads=reads,steps=steps-1,return_address=f"{r.pc:04X}",final_sp=f"{r.sp:04X}",bc=f"{r.bc:04X}",e=r.de&255,cleanup_entries=pcs[0x40b],blocked_cart_writes=attempts["cart"],blocked_other_writes=attempts["other"])
 if token_at is not None:
  assert reads==token_at and r.pc==0xc100 and r.sp==0xd000 and r.bc==0x1234
  assert pcs[0x40b]==0 and not attempts
 else:
  assert reads==65536 and r.pc==0xc200 and r.sp==0xd002 and r.bc==0xc100
  assert pcs[0x40b]==1 and attempts["cart"]==2
 free(g);dealloc(g);return got
if __name__=="__main__":
 print(json.dumps(dict(archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),hardware_access=False,effective_cart_writes=0,trials=[trial(t) for t in (1,17,65536,None)]),indent=2))

