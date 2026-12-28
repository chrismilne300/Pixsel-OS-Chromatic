"""Reproduce fixtures from digest-pinned existing R35 and R38 source; no ROM needed.
Usage python test.py PATH_TO_GEOMETRY.py R35_REPLAY.py R38_OVERLAY.py
"""
import sys,ast,hashlib,importlib.util,json,pathlib
from dataclasses import replace
from chain import ChainPreflight,ChainError,Plan
p=sys.argv
if len(p)!=4:raise SystemExit(__doc__)
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
geometry=module('r39_geometry',p[1]);validate=geometry.validate
def dig(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def subset(path,digest,functions,assign_names,ns):
 assert dig(path)==digest,(path,dig(path))
 tree=ast.parse(pathlib.Path(path).read_text())
 body=[]
 for node in tree.body:
  if isinstance(node,ast.FunctionDef) and node.name in functions:body.append(node)
  elif isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) and t.id in assign_names for t in node.targets):body.append(node)
 exec(compile(ast.Module(body=body,type_ignores=[]),path,'exec'),ns)
ns={}
subset(p[2],'3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8',{'sfn','lfn','fixture'},{'BASE','RES','FSZ','FAT','DATA','SECTORS','p16','p32'},ns)
subset(p[3],'c901d54c3554fdd58e6ce7e62109671939243b1aad10c2d679874eb4bd5723f0',{'payload','lba_of','overlay_fixture'},{'fileclusters'},ns)
BASE,FAT,DATA,FSZ,SECTORS=[ns[k] for k in ('BASE','FAT','DATA','FSZ','SECTORS')]
def base(kind='root'):return ns['fixture'](kind)
def overlay(size=32768,truncated=False):return ns['overlay_fixture'](size,True,truncated)
def geo(d): return validate(d[0],d[BASE],BASE+SECTORS)
def setlink(d,c,v,copy=None):
 for k in range(2) if copy is None else (copy,):
  s,o=divmod(c*4,512);a=FAT+k*FSZ+s
  b=bytearray(d.get(a,bytes(512)));b[o:o+4]=v.to_bytes(4,'little');d[a]=bytes(b)
records=[]
def run(name,d,c,kind='directory',size=None,error=None,chain=None,budget=65536,extra=None):
 g=geo(d);calls=[]
 def read(lba):calls.append(lba);return d[lba]
 t=ChainPreflight(g,read,budget)
 try:
  plan=t.plan(c,kind=kind,size=size)
 except ChainError as ex:
  actual_error=str(ex)
  assert error==actual_error,(name,error,actual_error)
  assert t.latched and not t._plans
  n=len(calls)
  try:t.plan(g.root_cluster)
  except ChainError as ex:assert str(ex)=='latched'
  else:raise AssertionError('unlatched')
  assert len(calls)==n
  result=dict(case=name,expected=error,actual=actual_error,accepted=False,metadata_reads=calls,latched=True,retry_reads=0)
 else:
  assert error is None,(name,error,plan)
  assert plan.clusters==tuple(chain),(name,plan.clusters,chain)
  if extra:extra(t,plan,g)
  result=dict(case=name,expected='accept',accepted=True,clusters=plan.clusters,extents=plan.extents,metadata_reads=calls,latched=False)
 assert all(FAT<=x<FAT+2*FSZ for x in calls),(name,calls)
 records.append(result)
def exact(t,p,g):
 assert p.extents==tuple((g.cluster_lba(c),g.sectors_per_cluster) for c in p.clusters)
 for l,n in p.extents:
  assert t.authorize(p,l,n)
  assert not t.authorize(p,l,n+1)
 assert not t.authorize(Plan(p.kind,p.clusters,p.extents,p.size),p.extents[0][0],1)
 assert not t.authorize(p,FAT,1)
def trim(t,p,g):
 assert p.extents[-1][1]==1,p
 assert not t.authorize(p,p.extents[-1][0],2)
run('R35_root',base(),2,chain=[2],extra=exact)
run('R35_fragmented_root',base('chain'),2,chain=[2,5],extra=exact)
run('R38_exact_file',overlay(),5,kind='file',size=32768,chain=ns['fileclusters'][:8],extra=exact)
run('R38_early_eoc',overlay(truncated=True),5,kind='file',size=32768,error='early_eoc')
run('R38_file_plus_one_byte',overlay(32769),5,kind='file',size=32769,chain=ns['fileclusters'][:9],extra=trim)
run('zero_file',base(),0,kind='file',size=0,chain=[])
run('zero_file_badcluster',base(),2,kind='file',size=0,error='zero_size_cluster')
run('bad_start_0',base(),0,error='start_or_next_cluster')
run('bad_start_1',base(),1,error='start_or_next_cluster')
run('bad_start_negative',base(),-1,error='start_or_next_cluster')
run('bad_start_bool',base(),True,error='start_or_next_cluster')
run('bad_start_overflow',base(),geo(base()).max_cluster+1,error='start_or_next_cluster')
for name,value,err in [('free',0,'free_cluster'),('reserved_1',1,'reserved_cluster'),('reserved_high',0x0ffffff0,'reserved_cluster'),('reserved_last',0x0ffffff6,'reserved_cluster'),('bad',0x0ffffff7,'bad_cluster'),('next_overflow',geo(base()).max_cluster+1,'cluster_range')]:
 d=base();setlink(d,2,value);run(name,d,2,error=err)
for eoc in (0x0ffffff8,0x0ffffffe,0xffffffff):
 d=base();setlink(d,2,eoc);run('EOC_%08x'%eoc,d,2,chain=[2])
d=base();setlink(d,2,2);run('self_loop',d,2,error='cluster_loop')
d=base();setlink(d,2,5);setlink(d,5,2);run('two_cluster_loop',d,2,error='cluster_loop')
d=base('chain');run('host_budget',d,2,budget=1,error='chain_budget')
d=base();setlink(d,2,5);setlink(d,5,130);setlink(d,130,0xffffffff);run('cross_FAT_sector',d,2,chain=[2,5,130],extra=exact)
d=base();setlink(d,2,geo(d).max_cluster);setlink(d,geo(d).max_cluster,0x0fffffff);run('last_cluster_in_volume',d,2,chain=[2,geo(d).max_cluster],extra=exact)
d=base();setlink(d,2,0xA0000005);setlink(d,5,0xFfffffff);run('mask_reserved_high_nibble',d,2,chain=[2,5])
d=base();setlink(d,2,0xFfffffff,copy=1);run('mirror_mask_normalized',d,2,chain=[2])
d=base();setlink(d,2,5,copy=1);run('mirror_disagreement',d,2,error='fat_mirror_mismatch')
d=base();del d[FAT+FSZ];run('mirror_missing_read',d,2,error='sector_failure')
d=base();d[FAT+FSZ]=b'\0';run('mirror_truncated_read',d,2,error='sector_size')
d=base('chain');run('file_overallocated',d,2,kind='file',size=4096,error='overallocated_chain')
run('file_budget',overlay(),5,kind='file',size=32768,budget=7,error='chain_budget')
run('file_volume_overflow',base(),2,kind='file',size=0xffffffff,error='size_exceeds_volume')
run('negative_size',base(),2,kind='file',size=-1,error='file_size')
run('oversized_integer',base(),2,kind='file',size=0x100000000,error='file_size')
run('directory_with_size',base(),2,size=32,error='directory_size')
# No cached plan authorized after a later failure. Active FAT semantics exercised separately below.
d=base();g=geo(d);calls=[];q=ChainPreflight(g,lambda x:(calls.append(x),d[x])[1]);plan=q.plan(2)
assert q.authorize(plan,DATA,1)
try:q.plan(1)
except ChainError:pass
else:raise AssertionError('expected chain failure')
assert not q.authorize(plan,DATA,1)
records.append(dict(case='revoked_plan_after_fault',accepted=False,metadata_reads=calls,latched=True,retry_reads=0))
# Mirroring disabled, second FAT selected: first FAT deliberately inconsistent.
d=base();b=bytearray(d[BASE]);b[40:42]=b'\x81\x00';d[BASE]=bytes(b);setlink(d,2,5,copy=0)
run('active_second_FAT',d,2,chain=[2])
print(json.dumps(dict(scope='Strict offline FAT32 chain preflight; no physical/device access; existing R35/R38 fixture builders extracted without emulator/ROM import',geometry_sha256=dig(p[1]),r35_sha256=dig(p[2]),r38_sha256=dig(p[3]),physical_access=False,case_count=len(records),accepted=sum(r['accepted'] for r in records),rejected=sum(not r['accepted'] for r in records),metadata_read_count=sum(len(r['metadata_reads']) for r in records),data_reads=0,results=records),indent=2))
