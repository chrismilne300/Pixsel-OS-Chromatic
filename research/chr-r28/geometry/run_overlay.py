"""R28 geometry guard + exact R25 CPU overlay. Old R27 fresh synthetic cursor mode."""
import sys,json
from pathlib import Path
from collections import Counter
r27=Path(sys.argv[7]);sys.path.insert(0,str(r27))
from overlay import run_native
rom,fixture,archive,lib,prior=map(Path,sys.argv[1:6]);model=int(sys.argv[6])
cases=json.loads(fixture.read_text())
def source(case,lba):return bytes.fromhex(cases[case]['sectors'][str(lba)])
def faultplan(case,mode,lba,n):return 'corrupt_payload' if mode==4 and lba==cases[case]['fault_lba'] and n==10 else None
def extra(g,read):
 def mem(a,n):return bytes(read(g,a+i) for i in range(n))
 h=mem(0xd000,32)
 return dict(receipt=h.hex(),records=mem(0xd020,h[5]*128).hex())
r=run_native(rom,archive,lib,prior,source,model=model,finish_bytes=b'R28N',fault_plan=faultplan,extra_receipt=extra,max_steps=40000000)
print(json.dumps(r,indent=2),flush=True)
h=bytes.fromhex(r['receipt']['receipt'])
assert h[:6]==b'R28N\x01\x18' and h[6:8]==b'\0\0'
assert not r['blocked_native_cart_writes']
assert Counter(x['fault'] for x in r['trials'] if x['fault'])=={'corrupt_payload':1}
