"""Run native R27 catalogue and exact R25 driver overlay in SameBoy.
Usage: run_integration.py TEST.gb FIXTURE.json OWNER.zip libsameboy.so PRIOR_ROOT [model]
Requires exact R26 cpu_provider.py on PYTHONPATH."""
import json,sys
from pathlib import Path
from collections import Counter
from overlay import run_native
rom,fixture,archive,lib,prior=map(Path,sys.argv[1:6])
model=int(sys.argv[6]) if len(sys.argv)>6 else 2
cases=json.loads(fixture.read_text())
faults={1:'cmd_tx_timeout',2:'cmd_rx_timeout',3:'token_timeout',4:'corrupt_payload'}
def source(case,lba):return bytes.fromhex(cases[case]['sectors'][str(lba)])
def faultplan(case,mode,lba,n):return faults.get(mode) if lba==cases[case]['fault_lba'] and n==10 else None
def extra(g,read):
 def mem(a,n):return bytes(read(g,a+i) for i in range(n))
 def u16(b,i):return int.from_bytes(b[i:i+2],'little')
 def u32(b,i):return int.from_bytes(b[i:i+4],'little')
 r=mem(0xd000,16)
 assert r[:4]==b'R27N' and r[4]==1 and r[14:]==bytes([119,128])
 result=dict(completed=r[4],record_count=r[5],failure_line=u16(r,6),assertions=u16(r,8),max_raw=u16(r,10),max_pairs=u16(r,12),raw_header_hex=mem(0xd000,32).hex(),raw_records_hex=mem(0xd020,r[5]*128).hex(),pages=[])
 for i in range(r[5]):
  row=mem(0xd020+128*i,128);page=row[9:]
  entries=[]
  for j in range(6):
   e=page[18*j:18*j+18];entry=dict(name=e[:13].split(b'\0')[0].decode('ascii'),kind=e[13],bytes=u32(e,14))
   if entry['kind']:entries.append(entry)
  result['pages'].append(dict(index=i,status=row[0],case=row[1],mode=row[2],page=row[3],sticky=row[4],raw=u16(row,5),pairs=u16(row,7),entries=entries,total=u16(page,112),epoch=u16(page,114),count=page[116],valid=page[117],more=page[118],fingerprint=u32(page,108),page_zeroed=not any(page)))
 return result
r=run_native(rom,archive,lib,prior,source,fault_plan=faultplan,model=model,extra_receipt=extra)
receipt=r['receipt']
print(json.dumps(r,indent=2),flush=True)
assert receipt['failure_line']==0,receipt
assert receipt['record_count']==22,receipt
assert not r['blocked_native_cart_writes']
assert all(x['stack_balanced'] for x in r['trials'])
assert Counter(x['fault'] for x in r['trials'] if x['fault'])==Counter(faults.values())
p=receipt['pages']
assert [x['name'] for x in p[0]['entries']]==['PXR15A.GB','OTHER.GBC','GB','GBC']
assert [x['name'] for x in p[1]['entries']]==['NESTED','DEMO.GB','LONGNA~1.GBC']
assert [x['name'] for x in p[2]['entries']]==['TEST2.GB']
assert p[3]['total']==p[4]['total']==12 and p[3]['more'] and not p[4]['more'] and p[3]['fingerprint']==p[4]['fingerprint']
assert p[5]['page_zeroed']
assert p[7]['entries'][0]['name']=='MILO.GBC' and p[7]['entries'][0]['bytes']==262144 and p[7]['entries'][1]['name']=='POCKET.GB'
assert p[8]['entries'][-1]['name']=='PIXSEL.GB'
for i in (9,12,15,18):
 assert p[i]['valid'] and p[i+1]['status']==3 and p[i+1]['sticky'] and p[i+1]['page_zeroed']
 assert p[i+2]['status']==1 and p[i+2]['sticky'] and p[i+2]['page_zeroed'] and p[i+2]['raw']==p[i+1]['raw']
assert p[21]['valid']
print('R27 independent host receipt verification PASS',file=sys.stderr)
