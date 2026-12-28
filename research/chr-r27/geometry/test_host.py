"""Host comparison against generated exact R06 oracle vectors."""
import ctypes as c,json,sys,hashlib
from pathlib import Path
p=Path(sys.argv[1]);vs=json.loads((p/'vectors.json').read_text());lib=c.CDLL(str((p/'geometry.so').resolve()))
class G(c.Structure):
 _fields_=[(k,c.c_uint32) for k in ('start','end','reserved','fatsz','spc','root','clusters','data')]
B=c.POINTER(c.c_uint8);CB=c.CFUNCTYPE(c.c_uint8,c.c_uint32,B)
f=lib.r27_geometry;f.restype=c.c_uint8;f.argtypes=[c.c_uint8,c.c_uint32,CB,B,c.POINTER(G)]
for v in vs:
 mem=(c.c_uint8*514)();mem[0]=mem[513]=0x5a
 g=G(*([0xa5a5a5a5]*8));calls=[]
 sectors={int(k):bytes.fromhex(x) for k,x in v['sectors'].items()}
 @CB
 def read(lba,ptr):
  calls.append(lba)
  if lba not in sectors:return 0
  c.memmove(ptr,sectors[lba],512);return 1
 ok=f(v['kind'],v['capacity'],read,c.cast(c.byref(mem,1),B),c.byref(g))
 actual=[getattr(g,k) for k,_ in G._fields_]
 assert ok==bool(v['expected']) and actual==(v['expected'] or [0]*8), (v['name'],ok,actual,v['expected'])
 assert calls==v['reads'],(v['name'],calls,v['reads'])
 assert mem[0]==mem[513]==0x5a
print(json.dumps(dict(comparison='R06 geometry oracle; caller verified synthetic fixture only',vectors=len(vs),valid=sum(bool(v['expected']) for v in vs),failed=0,physical_access=False,vector_sha256=hashlib.sha256((p/'vectors.json').read_bytes()).hexdigest()),indent=2))
