"""Compact the R50 JSON receipt; ignore SameBoy's trailing debug notice."""
import hashlib,json,sys
from pathlib import Path
o,n=json.JSONDecoder().raw_decode(Path(sys.argv[1]).read_text())
assert o['physical_access'] is False
canonical=json.dumps(o,sort_keys=True,separators=(',',':')).encode()
for r in o['results']:
    r['observations_columns']=['lba','status','cursor','bytes_copied','command_count']
    r['observations']=[[v[k] for k in r['observations_columns']] for v in r['observations']]
    r['commands_columns']=['command','arg','status']
    r['commands']=[[v[k] for k in r['commands_columns']] for v in r['commands']]
o['native_receipt_canonical_sha256']=hashlib.sha256(canonical).hexdigest()
print(json.dumps(o,separators=(',',':')))
