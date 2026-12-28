"""Independently check raw/adapted result assertions without emulation."""
import json,sys,hashlib,collections
from pathlib import Path
def parse(p):
 s=Path(p).read_text();return json.JSONDecoder().raw_decode(s[s.index('{'):])[0]['results']
def sha(b):return hashlib.sha256(b).hexdigest()
out={}
for name,p in [('raw',sys.argv[1]),('adapted',sys.argv[2])]:
 R=parse(p);ad=name=='adapted';assert len(R)==(30 if ad else 18)
 by=collections.defaultdict(list)
 for r in R:
  assert r['effective_cart_writes']==0 and r['stack_balanced'] and r['guards']
  by[r['model']].append({k:v for k,v in r.items() if k!='model'})
  lba=r['lba'];f=r['fault'];cmd=r['commands'][0]
  packet=b'\xff\x52'+lba.to_bytes(4,'big')+b'\xff'*3
  tx=bytes.fromhex(cmd['tx']);assert tx==(packet[:1] if f=='tx_timeout' else packet)
  assert cmd['arg']==lba and cmd['command']==82 and len(r['commands'])==1
  if f is None:
   assert (r['status'],r['cursor'],r['copy_writes'],r['stream_reads'])==(0,lba+1,512,515)
   assert r['payload_sha256']==sha(bytes((n*3+lba)&255 for n in range(512)))
  else:
   assert r['payload_sha256']==sha(b'\x5a'*512) and r['copy_writes']==0
   assert r['status']==(211 if f=='token_timeout' else 210)
   assert r['cursor']==(lba+1 if f=='token_timeout' and not ad else 0xffffffff)
   assert r['stream_reads']==(65537 if f=='token_timeout' else 0)
   if f in ('tx_timeout','rx_timeout'):assert cmd['rx']==0 and cmd['last_ready']==65536
 assert by[2]==by[517]
 out[name]=dict(cases=len(R),models=[2,517],native_records_identical=True,steps=sum(r['steps'] for r in R),successful_sectors=sum(bool(r['copy_writes']) for r in R),native_copied_bytes=sum(r['copy_writes'] for r in R),intercepted_cart_attempts=sum(sum(r['blocked_by_address'].values()) for r in R),effective_writes=0,token_fail_cursor_invalidated=ad)
print(json.dumps(out,indent=2))
