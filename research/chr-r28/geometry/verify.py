"""Independent receipt parse and R20 oracle differential of native guard results."""
import sys,json,struct,hashlib
from pathlib import Path
def load(p):return json.JSONDecoder().raw_decode(Path(p).read_text())[0]
direct,oracle=load(sys.argv[1]),load(sys.argv[2]);assert len(direct['results'])==2
def parse(x,model):
 h=bytes.fromhex(x['receipt']);raw=bytes.fromhex(x['records'])
 assert h[:6]==b'R28N\x01\x18' and h[6:8]==b'\0\0' and len(raw)==24*128
 assert struct.unpack_from('<H',h,8)[0]==26
 assert h[14:16]==bytes([119,128])
 results=[]
 for i in range(h[5]):
  b=raw[i*128:i*128+128];p=b[9:];status,case,mode,page,sticky=b[:5];gate=mode>>4;mode&=15
  raw_n,pairs=struct.unpack_from('<HH',b,5)
  assert raw_n<=1024 and pairs<=raw_n//2
  entries=[]
  for j in range(6):
   z=p[j*18:j*18+18]
   if z[13]:entries.append(dict(name=z[:13].split(b'\0')[0].decode('ascii'),kind=z[13],size=struct.unpack_from('<I',z,14)[0]))
  result=dict(i=i,case=case,status=status,gate=gate,mode=mode,page=page,sticky=bool(sticky),raw=raw_n,pairs=pairs,
             valid=bool(p[117]),entries=entries,total=int.from_bytes(p[112:114],'little'),zeroed=not any(p))
  if not oracle[case]['accepted']:
   assert status==1 and gate!=1 and sticky and not any(p)
   if i%2:assert results[-1]['case']==case and raw_n==results[-1]['raw']
  elif i not in (21,22):
   assert status==0 and gate==1 and p[117] and entries and not sticky
  results.append(result)
 assert results[21]['status']==3 and results[21]['zeroed'] and results[21]['sticky']
 assert results[22]['status']==1 and results[22]['zeroed'] and results[22]['raw']==results[21]['raw']
 assert results[23]['valid']
 assert sum(x['valid'] for x in results)==10
 return results
a,b=direct['results'];pa,pb=parse(a,a['model']),parse(b,b['model']);assert pa==pb
summary=dict(direct_models=[a['model'],b['model']],assertions_each=26,records_each=24,records=pa,
             independent_host_oracle=oracle,direct_image_sha256=direct['image_sha256'],zero_effective_device_writes=True)
if len(sys.argv)>3:
 overlay=load(sys.argv[3]);po=parse(overlay['receipt'],overlay['model'])
 assert po==pa
 assert overlay['effective_cart_writes']==0 and not overlay['blocked_native_cart_writes']
 assert all(t['stack_balanced'] and not t['effective_cart_writes'] for t in overlay['trials'])
 fixture=load(sys.argv[4])
 for t in overlay['trials']:
  s=bytes.fromhex(fixture[t['case']]['sectors'][str(t['lba'])])
  assert t['source_sha256']==hashlib.sha256(s).hexdigest()
  if t['fault']=='corrupt_payload':s=bytes([s[0]^1])+s[1:]
  assert t['copy_writes']==512 and t['copy_sha256']==hashlib.sha256(s).hexdigest()
 summary['overlay']={k:overlay[k] for k in ('model','steps','driver_calls','effective_cart_writes','image_sha256','min_sp')}
 summary['overlay']['blocked_driver_attempts']=sum(t['blocked_writes'] for t in overlay['trials'])
print(json.dumps(summary,indent=2))
