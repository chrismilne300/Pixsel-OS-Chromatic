"""R39 native CPU composition with independent host geometry gate.
Never accesses physical storage or produces ROM output. R38 native lower
and R35/R37 native upper are reused in separate simulated CPU contexts."""
import sys, pathlib, hashlib, json
P=pathlib.Path
_,compose,r35,scanner,cap,lib,geometry_path,chain_path=sys.argv
compose=str(P(compose).resolve());geometry_path=str(P(geometry_path).resolve())
r35=str(P(r35).resolve());scanner=str(P(scanner).resolve())
cap=str(P(cap).resolve());lib=str(P(lib).resolve())
assert hashlib.sha256(P(compose).read_bytes()).hexdigest()=='7dc048c2453b9e9e2434cf32b36e6cbedc62ceb4de8730b05cb29d43c84c0bbb'
sys.path.insert(0,str(P(geometry_path).parent))
assert hashlib.sha256(P(geometry_path).read_bytes()).hexdigest()=='34e1e3fcd2c85e3428550883525fc3cfe13cc4aa9d3549e2bce1daf21cb7cb96'
import geometry
chain_path=str(P(chain_path).resolve());sys.path.insert(0,str(P(chain_path).parent))
assert hashlib.sha256(P(chain_path).read_bytes()).hexdigest()=='05d862d82395eca4ac7bdc95a5848afbbec6c8d3db4b87839e463d95e9cb47b7'
import chain
assert str(P(chain.__file__).resolve())==chain_path
assert str(P(geometry.__file__).resolve())==geometry_path
# Import the already qualified R38 lower provider; no top-level test loop.
ns={'__file__':compose}
sys.argv=[compose,r35,scanner,cap,lib]
exec(compile(P(compose).read_text().split('results=[]')[0],compose,'exec'),ns)
high=ns['high'];source_r35=ns['s'];provide=ns['sector'];records=ns['records'];mod=ns['mod'];replace=ns['replace']
CAPACITY=high.BASE+high.SECTORS
class Session:
 def __init__(self,sectors):
  self.sectors=sectors;self.chain=None;self.plan=None
  self.mbr=None;self.start=None;self.geometry=None;self.latched=False;self.events=[]
 def reject(self,lba,reason,forwarded=False):
  self.latched=True;self.chain=None;self.plan=None;self.events.append(dict(lba=lba,dispatched=forwarded,status=0xd2,reason=str(reason)));return 0xd2,b''
 def read(self,model,lba,payload,fault):
  if self.latched:return self.reject(lba,'latched')
  try:
   if self.mbr is None:
    if lba!=0:raise geometry.GeometryError('MBR must be first')
   elif self.geometry is None:
    if lba!=self.start:raise geometry.GeometryError('only selected BPB permitted')
   else:
    self.geometry.check_lba(lba,1)
    g=self.geometry
    if not (g.first_fat_start<=lba<g.first_fat_start+g.fat_count*g.fat_sectors or self.chain.authorize(self.plan,lba,1)):
     raise geometry.GeometryError('outside root chain or FAT')
  except geometry.GeometryError as e:return self.reject(lba,e)
  status,data=provide(model,lba,payload,fault)
  if status:
   self.latched=True;self.chain=None;self.plan=None;self.events.append(dict(lba=lba,dispatched=True,status=status,reason='transport'));return status,b''
  try:
   if self.mbr is None:
    self.start=geometry.select_partition(data,CAPACITY).start;self.mbr=data
   elif self.geometry is None:
    self.geometry=geometry.validate(self.mbr,data,CAPACITY)
    # Real lower native calls read the exact FAT bytes used by the independent plan.
    def fatread(sector_lba):
     self.geometry.check_lba(sector_lba,1);st,b=provide(model,sector_lba,self.sectors[sector_lba],None)
     self.events.append(dict(lba=sector_lba,dispatched=True,status=st,reason='chain preflight'))
     if st:raise OSError('FAT transport')
     return b
    self.chain=chain.ChainPreflight(self.geometry,fatread)
    self.plan=self.chain.plan(self.geometry.root_cluster,kind='directory')
  except (geometry.GeometryError,chain.ChainError) as e:return self.reject(lba,e,True)
  self.events.append(dict(lba=lba,dispatched=True,status=0,reason='ok'));return 0,data
results=[];bounds_cases=[]
def finish(out,s,start,expected_ok):
 out['events']=list(s.events);out['lower_calls']=records[start:];out['latched']=s.latched
 assert sum(x['dispatched'] for x in s.events)==len(out['lower_calls'])
 assert not any(x['effective_cart_writes'] for x in out['lower_calls'])
 rows=out.get('rows',[])
 assert bool(rows)==expected_ok and s.latched!=expected_ok
 if expected_ok:
  assert s.geometry and all(s.geometry.data_start<=int(x['locator'],16)>>4<s.geometry.volume_end for x in rows)
 else:assert not out.get('published_rows')
 results.append(out)
# Native R35 positive fixtures; native materializer returns real rows.
for model in (2,517):
 for case in ('root','chain','fault'):
  s=Session(high.fixture(case));high.sector=s.read;i=len(records);out=high.replay(model,case);finish(out,s,i,case!='fault')
  if case!='fault':
   n=len(records);lba=2147484920 if case=='chain' else (s.geometry.volume_end if model==2 else s.geometry.data_start+8)
   status,_=s.read(model,lba,bytes(512),None)
   assert status==0xd2 and s.latched and s.plan is None and len(records)==n and not s.events[-1]['dispatched']
   assert s.read(model,high.BASE,bytes(512),None)[0]==0xd2 and len(records)==n
   bounds_cases.append(dict(model=model,case=case,rejected_lba=lba,lower_dispatches=0,events=s.events[-2:]))
# R37 native mount error paths, but no simulated hardware fault: malformed MBR
# and BPB read successfully in lower CPU, then rejected by independent parser.
src=P(scanner).read_text()
src=replace(src,"                    if failed:ret(err)\n                    else:store(dest,sectors[lba]);ret(0)","                    status,data=sector(model,lba,sectors[lba],None)\n                    if status==0:store(dest,data)\n                    ret(status)")
bad=mod('bad_geometry',src,[scanner,cap,lib],scanner)
orig=high.fixture
def corrupt(kind):
 def fixture(case):
  d=orig(case);lba=0 if kind=='mbr' else high.BASE;x=bytearray(d[lba])
  if kind=='mbr':x[458:462]=(CAPACITY+1).to_bytes(4,'little')
  elif kind=='bpb':x[13]=3
  else:
   for f in (high.FAT,high.FAT+high.FSZ):
    a=bytearray(d[f]);a[8:12]=(0x0ffffff7).to_bytes(4,'little');d[f]=bytes(a)
  d[lba]=bytes(x);return d
 return fixture
for model in (2,517):
 for kind in ('mbr','bpb','root-chain'):
  bad.fixture=corrupt(kind);s=Session(bad.fixture('root'));bad.sector=s.read;i=len(records)
  out=bad.scenario(model,kind if kind!='root-chain' else 'bpb',0xd2);out['case']='malformed-'+kind
  assert out['mount_status']==0xd2 and len(s.events)==(1 if kind=='mbr' else 2 if kind=='bpb' else 4)
  assert s.events[-1]['status']==0xd2 and all(x['status']==0 for x in records[i:])
  # Even an otherwise in-range read is refused once malformed geometry latches.
  assert s.read(model,high.BASE,bytes(512),None)[0]==0xd2
  assert len(records)-i==(1 if kind=='mbr' else 2 if kind=='bpb' else 4)
  finish(out,s,i,False)
print(json.dumps(dict(scope='native R38 sector data through independent geometry and root-chain gate; no physical access',geometry_sha256=hashlib.sha256(P(geometry_path).read_bytes()).hexdigest(),chain_sha256=hashlib.sha256(P(chain_path).read_bytes()).hexdigest(),scenarios=len(results),bounds_cases=bounds_cases,lower_calls=len(records),effective_writes=sum(x['effective_cart_writes'] for x in records),results=results),indent=2))
