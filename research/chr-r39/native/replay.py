"""Offline stock CPU FAT-chain adversarial replay using digest-pinned R35/R38 harnesses.
No device or firmware touch. A host gate intercepts 1283 before the synthetic provider.
The gate only understands the known test geometry, not arbitrary FAT32 cards.
"""
import sys,pathlib,hashlib,json,types,collections
P=pathlib.Path
if len(sys.argv)!=5:raise SystemExit('usage: replay.py R38_OVERLAY R35_REPLAY OWNER_CAPTURE SAMEBOY_LIBRARY')
_,overlay_path,scanner_path,owner,lib=sys.argv
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha(overlay_path)=='c901d54c3554fdd58e6ce7e62109671939243b1aad10c2d679874eb4bd5723f0'
assert sha(scanner_path)=='3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8'
def replace(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def mod(name,source,args,path):
 m=types.ModuleType(name);m.__file__=path;sys.argv=args;sys.modules[name]=m
 exec(compile(source,path,'exec'),m.__dict__)
 return m
# Malformed link at second cluster: 8KiB read before failure.
links={'exact':17,'free':0,'reserved-low':1,'bad':0xffffff7,'reserved-high':0xffffff0,'early-eoc':0xfffffff,'past-volume':75000,'self-cycle':11,'back-cycle':5}
class Gate:
 """Known fixture only. Separate attempt/dispatch, no access to actual controller."""
 def __init__(self,guarded,base,end,data,fat,fatend,budget=24):
  self.guarded=guarded;self.base=base;self.end=end;self.data=data;self.fat=fat;self.fatend=fatend;self.budget=budget;self.dispatched=[];self.refused=[];self.seen=set();self.latched=False
 def __call__(self,phase,lba,dest,count):
  reason=None
  if self.guarded:
   if self.latched:reason='sticky'
   elif len(self.dispatched)>=self.budget:reason='budget'
   elif count<1 or count>8 or not (0<=lba<2**32) or lba+count>2**32:reason='count_or_width'
   elif phase=='mount' and not (lba in (0,self.base) and count==1):reason='mount_region'
   elif phase!='mount' and not (self.base<=lba and lba+count<=self.end):reason='partition_bounds'
   elif phase!='mount' and (lba==self.base or lba==0):reason='metadata_phase'
   elif phase=='overlay' and 0xa000<=dest<0xb000:
    if not (count==8 and lba>=self.data and (lba-self.data)%8==0):reason='file_data_bounds'
    elif lba in self.seen:reason='cycle'
    else:self.seen.add(lba)
   elif phase in ('scan','overlay','materialize'):
    if dest==0xd4a2:
     if count!=1 or not self.fat<=lba<self.fatend:reason='fat_region'
    elif dest==0xd6a2:
     if count!=1 or lba<self.data:reason='directory_data_bounds'
     elif phase=='scan':
      if lba in self.seen:reason='cycle'
      else:self.seen.add(lba)
    else:reason='unknown_destination'
  elif len(self.dispatched)>=80:reason='raw_fixture_budget'
  q=dict(phase=phase,lba=lba,dest=dest,count=count)
  if reason:
   self.refused.append(dict(q,reason=reason));self.latched=True;return False
  self.dispatched.append(q);return True
# Reuse exact R38 source with narrow audited transformations.
s=P(overlay_path).read_text()
s=replace(s,'def run_case(model,case,size,present,fail_sector=None,truncate_chain=False):\n sectors=overlay_fixture(size,present,truncate_chain)',"""def run_case(model,case,size,present,fail_sector=None,truncate_chain=False,guarded=False,budget=24):
 sectors=overlay_fixture(size,present,truncate_chain)
 fatbuf=bytearray(sectors[FAT]);fatbuf[44:48]=p32(links[case]);sectors[FAT]=sectors[FAT+FSZ]=bytes(fatbuf)
 gate=Gate(guarded,BASE,BASE+SECTORS,DATA,FAT,FAT+FSZ,budget)
""")
s=replace(s,'     requests.append(dict(lba=lba,dest=dest,count=count,bank=bank,remain=word(0xc16c)))','''     requests.append(dict(lba=lba,dest=dest,count=count,bank=bank,remain=word(0xc16c)))
     if not gate('mount' if entry==0x1505 else 'overlay',lba,dest,count):
      ret(0xe2 if gate.guarded else 0xd2);continue''')
s=replace(s,'   assert all(logical[i]==payload(i//512)[i%512] for i in range(0x800,0x8000))','   content_match=all(logical[i]==payload(i//512)[i%512] for i in range(0x800,0x8000))')
s=replace(s,'  else:\n   assert not logical\n   actual_status=status','  else:\n   assert not logical\n   actual_status=status;content_match=None')
s=replace(s,'return dict(model=model,case=case,size=size,','return dict(model=model,case=case,guarded=guarded,content_match=content_match,dispatched=gate.dispatched,refused=gate.refused,size=size,')
ov=mod('r38_ov',s,[overlay_path,scanner_path,owner,lib],overlay_path)
ov.links=links;ov.Gate=Gate
# R35 root scanner adversarial replay: all eight sectors in second cluster occupied;
# no terminal marker. Then use mutated FAT[5] link. Full raw trace capped at 80
# synthetic requests; guarded scan uses stricter repeated data-sector + budget latch.
s=P(scanner_path).read_text()
s=replace(s,"def replay(model,case):\n sectors=fixture(case); g=init(alloc(),model);","""def replay(model,case,guarded=False,budget=24):
 sectors=fixture('chain');fatbuf=bytearray(sectors[FAT]);fatbuf[20:24]=p32(scanlinks[case]);sectors[FAT]=sectors[FAT+FSZ]=bytes(fatbuf)
 if case!='exact':
  deleted=bytearray(sfn('DELETED'));deleted[0]=0xe5
  for i in range(8):sectors[DATA+24+i]=bytes(deleted)*16
 gate=Gate(guarded,BASE,BASE+SECTORS,DATA,FAT,FAT+FSZ,budget)
 g=init(alloc(),model);""")
s=replace(s,"     if case=='fault' and lba==DATA+1:ret(0xd3);continue\n     assert lba in sectors,('unexpected sector',lba,requests);store(dest,sectors[lba]);ret(0);continue","""     phase='mount' if entry==0x1505 else ('scan' if entry==0x1892 else 'materialize')
     if not gate(phase,lba,dest,count):ret(0xe2 if gate.guarded else 0xd2);continue
     if lba not in sectors:ret(0xd2);continue
     store(dest,sectors[lba]);ret(0);continue""")
# Exact normal baseline includes materializer; negative tests stop before publication.
start=s.index("  if case=='fault':assert s==0xd3")
end=s.index("  return dict(model=model,",start)
s=s[:start]+"""  if case=='exact' and s==0:
   assert n==6
   for loc in locs:
    dest=0xc3bd;store(dest,b'\xa5'*0xe5);v=call(0x1d0b,p32(loc)+p16(dest));assert v==0,(loc,v,requests)
    raw=mem(dest,0xe5);rows.append(raw.split(b'\0',1)[0].decode('ascii'))
   assert rows==['ALPHA   GB ','SUBDIR     ','PIXSEL LAB.GBC','BETA    GBC','LAST HOME.GB','CHAINED GB '],rows
  elif s!=0:
   store(0xc136,bytes([255])*8)
  # All invalid cases report raw stock outcome and withhold publication.
""".replace("b'¥'","b'\\xa5'").replace("b'\0'","b'\\0'")+s[end:]
s=replace(s,'return dict(model=model,case=case,mount_status=m,','return dict(model=model,case=case,guarded=guarded,dispatched=gate.dispatched,refused=gate.refused,mount_status=m,')
sc=mod('r39_scan',s,[scanner_path,owner,lib],scanner_path)
sc.Gate=Gate;sc.scanlinks={'exact':0xfffffff,'free':0,'reserved-low':1,'bad':0xffffff7,'reserved-high':0xffffff0,'past-volume':75000,'self-cycle':5,'back-cycle':2,'full-cluster-eoc':0xfffffff}
out=[]
for model in (2,517):
 for name in links:
  for guarded in (False,True):
   r=ov.run_case(model,name,32768,True,guarded=guarded)
   r['type']='overlay';out.append(r)
   print('overlay',model,name,guarded,r['open_load_return'],r['overlay_jump'],r['content_match'],r['refused'],file=sys.stderr)
 for name in sc.scanlinks:
  for guarded in (False,True):
   r=sc.replay(model,name,guarded);r['type']='scan';out.append(r)
   print('scan',model,name,guarded,r['scan_status'],r['count'],r['refused'],file=sys.stderr)
 for guarded in (False,True):
  if guarded:
   r=ov.run_case(model,'exact',32768,True,guarded=True,budget=7);r['type']='overlay_budget';out.append(r)
   r=sc.replay(model,'exact',True,budget=7);r['type']='scan_budget';out.append(r)
for r in out:
 assert not r['actual_cartridge_writes'] if r['type'].startswith('overlay') else not r['effective_cart_writes']
 if r['guarded']:
  for q in r['dispatched']:
   assert q['phase']=='mount' and q['lba'] in (0,64) or q['phase']!='mount' and 64<=q['lba'] and q['lba']+q['count']<=600064,q
  if r['case']!='exact' or r['type'].endswith('_budget'):
   assert len(r['refused'])==1 and r['refused'][0]['reason'] in ('partition_bounds','budget','file_data_bounds','directory_data_bounds','cycle'),r
   assert not r.get('overlay_jump',False) and (r.get('open_load_return')==226 or r.get('scan_status')==226),r
   assert not r.get('rows',[]),r
  else:
   assert not r['refused'] and (r.get('content_match') is True or r.get('rows') and len(r['rows'])==6),r
 elif r['type']=='overlay' and r['case'] in ('self-cycle','back-cycle'):
  assert r['overlay_jump'] and not r['content_match'],r

expected_lba={'free':1280,'reserved-low':1288,'bad':2147484856,'reserved-high':2147484800,'early-eoc':2147484920,'past-volume':601280,'full-cluster-eoc':2147484920}
for r in out:
 if r['case']=='exact' and not r['type'].endswith('_budget'):
  if r['type']=='overlay':assert r['overlay_jump'] and r['content_match'] is True
  else:assert r['scan_status']==0 and len(r['rows'])==6
 if not r['guarded'] and r['case'] in expected_lba:
  assert r['dispatched'][-1]['lba']==expected_lba[r['case']]
  assert not r.get('overlay_jump',False) and (r.get('open_load_return')==210 or r.get('scan_status')==210)
 if not r['guarded'] and r['type']=='scan' and r['case'] in ('self-cycle','back-cycle'):
  assert r['scan_status']==210 and len(r['dispatched'])==80 and r['refused'][0]['reason']=='raw_fixture_budget'
  assert r['count']==(5 if r['case']=='self-cycle' else 25)
for a in [r for r in out if r['model']==2]:
 b=next(r for r in out if r['model']==517 and r['type']==a['type'] and r['case']==a['case'] and r['guarded']==a['guarded'])
 for k in ('dispatched','refused','rows','count','scan_status','open_load_return','content_match','overlay_jump','staged_bytes'):
  assert a.get(k)==b.get(k),(a['type'],a['case'],k)
print(json.dumps(dict(scope='R35/R38 native CPU with synthetic provider and known-fixture host gate; no physical access; no output firmware',sources={'overlay':sha(overlay_path),'scanner':sha(scanner_path)},results=out),indent=2))
