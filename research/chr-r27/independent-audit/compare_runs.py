"""Audit identical native traces and actual sector data against the synthetic fixture."""
import json,hashlib,sys
from pathlib import Path
from collections import Counter
def load(p):return json.JSONDecoder().raw_decode(Path(p).read_text())[0]
def sha(b):return hashlib.sha256(b).hexdigest()
a,b,f=map(load,sys.argv[1:4])
assert a["model"]!=b["model"] and a["image_sha256"]==b["image_sha256"]
assert a["receipt"]["pages"]==b["receipt"]["pages"] and a["trials"]==b["trials"]
for r in (a,b):
 assert not r["physical_access"] and not r["effective_cart_writes"] and not r["blocked_native_cart_writes"]
 assert r["driver_calls"]==len(r["trials"])==756 and r["receipt"]["failure_line"]==0
 for t in r["trials"]:
  lba=t["lba"];s=bytes.fromhex(f[t["case"]]["sectors"][str(lba)])
  pkt=bytes.fromhex(t["packet"]["tx"]);full=b"\xff\x52"+lba.to_bytes(4,"big")+b"\xff"*3
  assert pkt==full[:len(pkt)] and t["packet"]["argument"]==lba
  assert t["stack_balanced"] and not t["effective_cart_writes"]
  if not t["status"]:
   assert t["copy_writes"]==512 and t["stream_reads"]==515 and t["source_sha256"]==sha(s)
   assert t["copy_sha256"]==sha(bytes([s[0]^1])+s[1:] if t["fault"]=="corrupt_payload" else s)
  else:assert t["copy_writes"]==0 and t["copy_sha256"] is None
 print(json.dumps(dict(model=r["model"],native_assertions=r["receipt"]["assertions"],calls=r["driver_calls"],faults=dict(Counter(t["fault"] for t in r["trials"] if t["fault"])),blocked_driver_writes=sum(t["blocked_writes"] for t in r["trials"]),stack_min=r["min_sp"],steps=r["steps"],image_sha256=r["image_sha256"],raw_sha256=sha(Path(sys.argv[1 if r is a else 2]).read_bytes())),sort_keys=True))
print("Both complete native transaction arrays and pages identical; CPU successful data matches fixture except deliberate corruption.")
