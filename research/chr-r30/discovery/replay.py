"""Native fixture only; use R29 pinned SameBoy binding definitions."""
import sys, pathlib, json, ctypes as C, hashlib
# Extract only the previously pinned initialization binding section, never load capture.
assert hashlib.sha256(pathlib.Path(sys.argv[3]).read_bytes()).hexdigest()=="e77518343cbc4a2dde31b853233aa377fed379abead9336337663d96e37f1930"
src=pathlib.Path(sys.argv[3]).read_text()
s=src[src.index("U8=C.c_uint8"):src.index("def replay(")]
# The original bindings include a capture-specific hash/load at module level;
# replace it with our fixture-only library path and exact digest verification.
a=s.index("rom=Path(");b=s.index("h=C.CDLL",a)
s=s[:a]+"lib=Path(sys.argv[1]); assert sha(lib.read_bytes())=='314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c'\n"+s[b:]
from pathlib import Path
import collections
exec(s)
rom=Path(sys.argv[2]).read_bytes();out=[]
for model in (2,517):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 bb=C.create_string_buffer(rom);load(g,bb,len(rom))
 boot=bytearray(256);boot[:4]=bytes.fromhex("F3 C3 FC 00");boot[252:]=bytes([0x3e,0x11 if model==517 else 1,0xe0,0x50]);bo=C.create_string_buffer(bytes(boot));bootload(g,bo,256)
 blocked=[]
 @WT
 def wr(_g,a,v):
  if a<0x8000 or 0xa000<=a<0xc000 or a in (0xff01,0xff02):blocked.append(a);return False
  return True
 wrset(g,wr)
 try:
  for i in range(5000000):
   run(g)
   if i%1024==0 and read(g,0xd000)==0xa9:break
  else:raise AssertionError((model,read(g,0xd001)))
  r=[read(g,0xd000+j) for j in range(48)]
  assert r[:3]==[0xa9,0,9] and not blocked
  results=[r[4+4*j:8+4*j] for j in range(9)]
  assert [v[0] for v in results]==[1,4,3,5,4,4,1,5,4]
  assert all(v[3]==0 for v in results)
  out.append(dict(model=model,steps=i+1,results=results,blocked_writes=len(blocked)))
 finally:free(g);dealloc(g)
assert out[0]["results"]==out[1]["results"]
print(json.dumps({"rom_sha256":hashlib.sha256(rom).hexdigest(),"physical_access":False,"records":out},indent=2))
