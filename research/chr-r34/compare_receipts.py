"""Compare new fixture receipt to pinned R29 adapted receipt; no device access."""
import hashlib,json,sys
from pathlib import Path
D=lambda b:hashlib.sha256(b).hexdigest()
p,q=map(Path,sys.argv[1:3]); assert D(p.read_bytes())=='ffff6e7ae09ccc94d7ed0c7f8a2a9851ff608e6a0c19dee98d0e8adab86b3ea0'
a,b=[json.JSONDecoder().raw_decode(x.read_text())[0]['results'] for x in (p,q)]; assert len(a)==len(b)==30
fields=['model','lba','fault','status','cursor','commands','payload_sha256','copy_writes','stream_reads','steps','effective_cart_writes','stack_balanced','guards','distinct_pc']
for x,y in zip(a,b):
 assert all(x[k]==y[k] for k in fields),[(k,x[k],y[k]) for k in fields if x[k]!=y[k]]
 assert {k:v for k,v in x['blocked_by_address'].items() if k!='0213'}==y['blocked_by_address']
 if y['fault'] is None:assert sum(x['blocked_by_address'].values())==22 and sum(y['blocked_by_address'].values())==19
assert sum(x['fault'] is None for x in b)==6
print(json.dumps(dict(cases=len(b),positive=6,negative=24,exact_fields_preserved=fields,all_remaining_cart_store_counts_identical=True,old_shadow_stores_total_removed=sum(x['blocked_by_address'].get('0213',0) for x in a),success_cart_attempts_before=22,success_cart_attempts_after=19,physical_access=False,rom_emitted=False,receipt_sha256=D(q.read_bytes())),indent=2))
