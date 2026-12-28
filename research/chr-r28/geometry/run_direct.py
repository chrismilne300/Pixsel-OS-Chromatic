"""Actual native C direct-fixture regression through SameBoy, independent of overlay transport."""
import sys, json, ctypes as c, hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[4]);from cpu_provider import build_fixture
archive,lib,prior=map(Path,sys.argv[1:4]); image=Path(sys.argv[5]).read_bytes()
h,_=build_fixture(archive,lib,prior)
def execute(model):
 g=h.init(h.alloc(),model); pix=(c.c_uint32*(160*144))();h.pixset(g,pix);h.rgb_set(g,h.rgb)
 rombuf=c.create_string_buffer(image);h.load(g,rombuf,len(image))
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
 bootbuf=c.create_string_buffer(bytes(boot));h.bootload(g,bootbuf,256);h.turbo(g,True,True)
 read=h.fn('GB_read_memory',h.U8,h.P,h.U16);r=h.reg(g).contents
 illegal=[]; minsp=0xffff
 @h.WT
 def wr(_g,a,v):
  if a<0x8000 or 0xa000<=a<0xc000 or a in (0xff01,0xff02):illegal.append((a,v));return False
  return True
 try:
  for _ in range(20):
   if r.pc==0x100:break
   h.run(g)
  assert r.pc==0x100
  h.write_cb(g,wr)
  for chunk in range(30000):
   for i in range(4096):h.run(g)
   minsp=min(minsp,r.sp)
   if bytes(read(g,0xd000+i) for i in range(4))==b'R28N':break
  else:raise AssertionError(('budget',r.pc,hex(r.sp)))
  header=bytes(read(g,0xd000+i) for i in range(32))
  result=bytes(read(g,0xd020+i) for i in range(header[5]*128))
  assert not illegal
  return dict(model=model,steps_upper_bound=(chunk+1)*4096,min_sampled_sp=f'{minsp:04X}',receipt=header.hex(),records=result.hex(),effective_writes=0,physical_access=False)
 finally:h.free(g);h.dealloc(g)
print(json.dumps(dict(image_sha256=hashlib.sha256(image).hexdigest(),results=[execute(i) for i in (2,517)]),indent=2))
