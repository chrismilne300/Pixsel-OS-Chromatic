"""R38 offline composition of R34 lower CPU replay and R35 native FAT scanner.
Separate emulated CPU for each sector provider call; no hardware or firmware output.
Existing exact source files are digest-pinned before instrumenting."""
import sys,hashlib,json,types,pathlib
P=pathlib.Path
root=P(__file__).resolve().parent
_,r35,scanner,cap,lib=sys.argv
cap=str(P(cap).resolve());lib=str(P(lib).resolve())
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha(r35)=='3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8'
assert sha(scanner)=='58574f7311534f35f7bb26fa1da70d4c638d224ce989b658fa41cefc0c84db5e'
assert sha(root/'relocate.py')=='d24ee7f50ce909e597054d3801346d5094e1133c0ea15e326b51826f46d442be'
def mod(name,src,args,source):
 m=types.ModuleType(name);m.__file__=str(source);sys.argv=args;sys.modules[name]=m
 exec(compile(src,str(source),'exec'),m.__dict__);return m
# Apply exact R34 transform, then replace ONLY fixture payload and receipt.
reloc=(root/'relocate.py').read_text()
assert reloc.count("exec(compile(s,str(base),'exec')")==1
ns={'__file__':str(root/'relocate.py')};sys.argv=['relocate',str(root/'raw_native.py'),cap,lib,'--adapted']
exec(compile(reloc.split("exec(compile(s,str(base),'exec')")[0],str(root/'relocate.py'),'exec'),ns)
s=ns['s']
def replace(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
s=replace(s,'def replay(model,lba,fault):','def replay(model,lba,fault,payload):')
s=replace(s,'payload=bytes((n*3+lba)&255 for n in range(512))','assert len(payload)==512')
s=replace(s,'payload_sha256=sha(buf),','payload=buf.hex(),payload_sha256=sha(buf),')
lower=mod('r34_lower',s,['raw_native.py',cap,lib,'--adapted'],root/'raw_native.py')
# R35 module includes C ABI and fixtures, reused by R37 scanner fault harness.
records=[]
def sector(model,lba,payload,fault):
 out=lower.replay(model,lba,fault,payload);data=bytes.fromhex(out.pop('payload'))
 assert out['status']==0 if fault is None else out['status'] in (0xd2,0xd3)
 assert not out['effective_cart_writes'] and out['guards'] and out['stack_balanced']
 assert '0213' not in out['blocked_by_address']
 records.append(out)
 return out['status'],data
s=P(r35).read_text()
s=replace(s,"     if case=='fault' and lba==DATA+1:ret(0xd3);continue\n     assert lba in sectors,('unexpected sector',lba,requests);store(dest,sectors[lba]);ret(0);continue","     assert lba in sectors,('unexpected sector',lba,requests)\n     status,data=sector(model,lba,sectors[lba],'token_timeout' if case=='fault' and lba==DATA+1 else None)\n     if status==0:store(dest,data)\n     ret(status);continue")
# Need sector available before first call, not during definitions.
high=mod('r35_replay',s,[r35,cap,lib],r35);high.sector=sector
results=[]
for model in (2,517):
 for case in ('root','chain','fault'):
  i=len(records);out=high.replay(model,case);out['lower_calls']=records[i:];out['case_type']='R35 baseline integration'
  assert len(out['lower_calls'])==len(out['sector_requests'])
  results.append(out)
# Independently reuse R37 error-site harness to exercise actual driver failure
# status at selected points, excluding deliberate unsafe retry experiment.
s=P(scanner).read_text()
# Fault driver error category actual status is verified by prior R34 wrapper.
s=replace(s,"                    if failed:ret(err)\n                    else:store(dest,sectors[lba]);ret(0)","                    status,data=sector(model,lba,sectors[lba],('bad_status' if err==0xd2 else 'token_timeout') if failed else None)\n                    assert status==(err if failed else 0)\n                    if status==0:store(dest,data)\n                    ret(status)")
# Keep original R37 native bad retry path as *offline negative regression*.
# It explicitly asserts no extra sector callback.
fault_high=mod('fault_high',s,[scanner,cap,lib],scanner);fault_high.sector=sector
for model in (2,517):
 for kind,err in (('mbr',0xd2),('fat',0xd3),('materializer',0xd2)):
  i=len(records);out=fault_high.scenario(model,kind,err);out['lower_calls']=records[i:];out['case_type']='R37 error integration';results.append(out)
# Host reference supervisor; never compiled into cartridge firmware.
guard=s
guard=replace(guard,'errors=[];requests=[];steps=0;blocked=[]','errors=[];requests=[];steps=0;blocked=[];latched=False;refusals=0')
guard=replace(guard,'            nonlocal steps\n','            nonlocal steps,latched,refusals\n            if latched:refusals+=1;return 0xe1\n')
guard=replace(guard,'            return r.de&255','            status=r.de&255\n            if status and entry!=0x4cc4:store(0xc136,bytes([255])*8);latched=True\n            return status')
start=guard.index('                assert dword(0xc136)==DATA\n')
stop=guard.index('        # An all-or-nothing publication',start)
guard=guard[:start]+guard[stop:]
guard=replace(guard,'        assert err in (m,s,v) and not published_rows','        assert err in (m,s,v) and not published_rows and latched\n        assert mem(0xc136,8)==bytes([255])*8\n        n=len(requests);assert call(0x1892,p32(0))==0xe1 and len(requests)==n and refusals==1')
guard=replace(guard,'published_rows=published_rows,requests=requests','latched=latched,refusals=refusals,tags_invalidated=True,published_rows=published_rows,requests=requests')
guard_high=mod('guard_high',guard,[scanner,cap,lib],scanner);guard_high.sector=sector
for model in (2,517):
 for kind in ('mbr','bpb','first-root','second-root','fat','chain-root','materializer'):
  for err in (0xd2,0xd3):
   i=len(records);out=guard_high.scenario(model,kind,err);out['case_type']='guarded composed';out['lower_calls']=records[i:];results.append(out)
print(json.dumps(dict(scope='R34 and R35/R37 independent native CPU replay composition, modeled controller, no physical access',source_hashes={'r35':sha(r35),'r37_scanner':sha(scanner),'relocation':sha(root/'relocate.py')},scenario_count=len(results),sector_calls=len(records),successful_reads=sum(x['status']==0 for x in records),failed_reads=sum(x['status']!=0 for x in records),modeled_bus_store_attempts=sum(sum(x['blocked_by_address'].values()) for x in records),physical_access=False,results=results),indent=2))
