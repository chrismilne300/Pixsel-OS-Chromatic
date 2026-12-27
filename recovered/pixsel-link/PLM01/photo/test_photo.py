"""Independent Python reference, deterministic original fixtures and byte-level C round trips."""
import ctypes as C,random,sys,pathlib,zlib
lib=C.CDLL(sys.argv[1]);size=3584
for name in ('pl_photo_gbc_to_lab10','pl_photo_lab10_to_gbc'):
 f=getattr(lib,name);f.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t];f.restype=C.c_int
def run(fn,data):
 src=C.create_string_buffer(data,size);dest=C.create_string_buffer(size)
 assert fn(src,size,dest,size)==1
 return dest.raw
def ref(t):
 out=bytearray(size)
 for y in range(112):
  for x in range(128):
   off=((y//8)*16+x//8)*16+(y%8)*2;sh=7-x%8
   v=((t[off]>>sh)&1)|(((t[off+1]>>sh)&1)<<1)
   idx=y*128+x;out[idx//4]|=v<<(6-2*(idx%4))
 return bytes(out)
rng=random.Random(2712)
samples=[bytes(size),bytes([255])*size,bytes([255,0])*(size//2),bytes([0,255])*(size//2)]
samples += [rng.randbytes(size) for _ in range(100)]
for t in samples:
 p=run(lib.pl_photo_gbc_to_lab10,t);assert p==ref(t);assert run(lib.pl_photo_lab10_to_gbc,p)==t
print(f'PASS {len(samples)} image patterns, {len(samples)*128*112} pixel indices, exact round trips')
src=C.create_string_buffer(size);dst=C.create_string_buffer(size);assert lib.pl_photo_gbc_to_lab10(src,size-1,dst,size)==0
assert lib.pl_photo_lab10_to_gbc(src,size,dst,size-1)==0;assert lib.pl_photo_gbc_to_lab10(src,size,src,size)==0
assert lib.pl_photo_gbc_to_lab10(None,size,dst,size)==0
print('PASS length, capacity, identical-buffer and null guards')
if len(sys.argv)>2:
 for name in sys.argv[2:]:
  t=pathlib.Path(name).read_bytes();p=run(lib.pl_photo_gbc_to_lab10,t);assert p==ref(t);assert run(lib.pl_photo_lab10_to_gbc,p)==t
  print('PASS recovered PL14IR fixture',pathlib.Path(name).name,'source CRC32',f'{zlib.crc32(t):08x}','packed CRC32',f'{zlib.crc32(p):08x}')
