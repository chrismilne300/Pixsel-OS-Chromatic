"""Independent expected sequence / fault / native receipt audit."""
import json,sys,collections
from pathlib import Path
s=Path(sys.argv[1]).read_text();obj=json.JSONDecoder().raw_decode(s[s.index('{'):])[0];assert obj['native_sticky'] and obj['fixture_only'] and not obj['physical_access']
results=obj['results'];assert len(results)==22
wanted={'healthy':[(0,[82]),(0,[]),(0,[76,82]),(0,[76,82]),(0,[76])],'inactive_close':[(0,[])],'first_token':[(211,[82]),(225,[])],'start_tx':[(210,[82]),(225,[])],'start_rx':[(210,[82]),(225,[])],'start_status':[(210,[82]),(225,[])],'seq_token':[(0,[82]),(211,[]),(225,[])],'stop_tx':[(0,[82]),(255,[76]),(225,[])],'stop_rx':[(0,[82]),(255,[76]),(225,[])],'stop_status':[(0,[82]),(211,[76]),(225,[])],'stop_busy':[(0,[82]),(255,[76]),(225,[])]}
by=collections.defaultdict(list);records=[]
for case in results:
 by[case['model']].append({k:v for k,v in case.items() if k!='model'})
 rr=case['records'];records+=rr
 assert [(r['e'],[c['cmd'] for c in r['commands']]) for r in rr]==wanted[case['mode']]
 for r in rr:
  assert r['effective_cart_writes']==0 and r['stack_balanced'] and r['guards'] and r['sticky']==bool(r['e'])
  if r['e']==225:assert not r['commands'] and r['blocked']==r['nread']==0 and r['final_state']==r['initial_state']
  elif r['e']:assert r['cursor']==0xffffffff
  if r['copy_writes']:assert r['copy_writes']==512 and r['source']==r['lba'] and r['cursor']==r['lba']+1 and r['nread']==515
  for c in r['commands']:
   data=bytes.fromhex(c['wire']);want=b'\xff'+bytes([c['cmd']])+c['arg'].to_bytes(4,'big')+b'\xff'*3
   assert data==want[:len(data)] and (c['cmd']!=76 or c['arg']==0)
   f=r['fault']
   if f in ('stop_tx','stop_rx','start_tx','start_rx'):assert c['last_ready']==65536 and c['rx']==0
  if r['fault']=='stop_busy':assert r['post_ready']==65536 and r['final_state']=='stop_pending'
assert by[2]==by[517] and len(by[2])==11
print(json.dumps(dict(scenarios=len(results),calls=len(records),driver_calls=sum(r['e']!=225 for r in records),commands=sum(len(r['commands']) for r in records),CMD12=sum(c['cmd']==76 for r in records for c in r['commands']),CMD18=sum(c['cmd']==82 for r in records for c in r['commands']),native_sticky_refusals=sum(r['e']==225 for r in records),successful_reads=sum(bool(r['copy_writes']) for r in records),native_copied_bytes=sum(r['copy_writes'] for r in records),steps=sum(r['steps'] for r in records),blocked_attempts=sum(r['blocked'] for r in records),effective_writes=0,models_identical=True,physical_access=False),indent=2))
