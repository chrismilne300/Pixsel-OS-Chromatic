"""Exact R26 source with instrumentation for *attempted* blocked writes.
No device or firmware. No command recipes: values not retained, only address/PC/count.
Usage: python audit_attempted_bus.py OWNER.zip libsameboy.so R26_CPU_DIR
"""
import hashlib, json, sys
from pathlib import Path
from collections import Counter
a,lib,root=map(Path,sys.argv[1:])
p=root/'cpu_provider.py';txt=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5700cad427658a78a264682b4644d4a4c203bfb49ebbdd7a9c9ba885d094ecfd'
def change(old,new):
    global txt
    assert txt.count(old)==1
    txt=txt.replace(old,new)
change('blocked=[];unexpected=[];written=[];pcs=Counter()', 'blocked=[];unexpected=[];written=[];pcs=Counter();attempts=Counter()')
change('blocked.append((a,v))','blocked.append((a,v));attempts[(a,r.pc)]+=1')
change('blocked_cart_writes=len(blocked),effective_cart_writes=0,','blocked_cart_writes=len(blocked),effective_cart_writes=0,blocked_by_address_pc=[(f"{a:04X}",f"{pc:04X}",n) for (a,pc),n in sorted(attempts.items())],')
ns={'__file__':str(p),'__name__':'r27_bus_audit'}
exec(compile(txt,str(p),'exec'),ns)
provider=ns['CpuSectorProvider'](a,lib,root/'prior',lambda lba: bytes((i+lba)&255 for i in range(512)))
for lba in (0,42):
    assert provider.read_sector(lba)==bytes((i+lba)&255 for i in range(512))
for fault in ('cmd_tx_timeout','cmd_rx_timeout','token_timeout','bad_status'):
    assert provider.read_sector(42,fault) is None
assert provider.read_sector(42,'corrupt_payload')!=bytes((i+42)&255 for i in range(512))
totals=Counter()
for r in provider.records:
    assert r['effective_cart_writes']==0
    assert sum(n for _,_,n in r['blocked_by_address_pc'])==r['blocked_cart_writes']
    totals.update(Counter({(a,pc):n for a,pc,n in r['blocked_by_address_pc']}))
print(json.dumps(dict(physical_access=False,fixture_only=True,actual_cpu=True,trials=[{k:r[k] for k in ('lba','fault','status','blocked_cart_writes','blocked_by_address_pc','effective_cart_writes')} for r in provider.records],aggregate=[(a,pc,n) for (a,pc),n in sorted(totals.items())]),indent=2))
