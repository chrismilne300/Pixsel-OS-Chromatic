"""Reuse exact prior SameBoy Python bindings; standalone synthetic geometry only."""
import ctypes as c,json,hashlib,sys
from pathlib import Path
from collections import Counter
rompath,lp,prior=map(Path,sys.argv[1:])
h=prior.read_bytes()
assert hashlib.sha256(h).hexdigest()=='8a90cde2e0a7b21da3b103f7b5c8fb5427bb5629e986f7cc62127cf76d546879'
assert hashlib.sha256(lp.read_bytes()).hexdigest()=='314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c'
code=h.decode().split('lib=c.CDLL(str(lp))',1)[1].split('def trial(token_at):',1)[0]
exec('lib=c.CDLL(str(lp))'+code)
read=fn('GB_read_memory',U8,P,U16)
image=rompath.read_bytes();assert len(image)==32768 and image[0x147]==image[0x149]==0
def go(model):
 g=init(alloc(),model)
 pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
 rb=c.create_string_buffer(image);load(g,rb,len(image))
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
 bb=c.create_string_buffer(bytes(boot));bootload(g,bb,256);turbo(g,True,True)
 r=reg(g).contents
 cart=[];unexpected_reads=[];minsp=0xffff
 @RT
 def rd(_g,a,v):
  if 0xa000<=a<0xc000:unexpected_reads.append(a);return 0
  return v
 @WT
 def wr(_g,a,v):
  if a<0x8000 or 0xa000<=a<0xc000 or a in (0xff01,0xff02):cart.append(a);return False
  return True
 try:
  for _ in range(20):
   if r.pc==0x100:break
   run(g)
  assert r.pc==0x100
  for a in range(0xd000,0xd010):write(g,a,0xa5)
  assert bytes(read(g,a) for a in range(0xd000,0xd004))!=b'PXG7'
  read_cb(g,rd);write_cb(g,wr)
  for i in range(1,10000000):
   if r.sp>=0xc000:minsp=min(minsp,r.sp)
   if bytes(read(g,a) for a in range(0xd000,0xd004))==b'PXG7':break
   run(g)
  else:raise AssertionError('step budget')
  receipt=bytes(read(g,a) for a in range(0xd000,0xd007))
  assert receipt==b'PXG7'+bytes((0,51,32)),receipt
  assert i>10000 and not cart and not unexpected_reads
  return dict(model=model,cpu_steps=i,memory_receipt=receipt.hex(),failed_index_1based=0,vectors=51,geometry_bytes=32,min_sp=f'{minsp:04X}',blocked_cart_or_serial_writes=len(cart),unexpected_external_reads=len(unexpected_reads),physical_io=False)
 finally:
  free(g);dealloc(g)
print(json.dumps(dict(rom_sha256=hashlib.sha256(image).hexdigest(),sameboy_sha256=hashlib.sha256(lp.read_bytes()).hexdigest(),fixture_only=True,results=[go(2),go(0x205)]),indent=2))
