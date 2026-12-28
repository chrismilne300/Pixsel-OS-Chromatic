"""Native stock open/load/restore replay with disposable synthetic FAT32 fixture;
never touch hardware, filesystems, or firmware. All logical cartridge writes
captured and suppressed. Uses exact R35 test infrastructure and owner capture."""
import sys, pathlib, hashlib, json, collections
if len(sys.argv)!=4:raise SystemExit('usage: replay.py R35_REPLAY OWNER_CAPTURE SAMEBOY_LIBRARY')
prior,owner,libfile=sys.argv[1:]
assert hashlib.sha256(pathlib.Path(prior).read_bytes()).hexdigest()=='3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8'
sys.argv=[prior,owner,libfile]
import importlib.util
spec=importlib.util.spec_from_file_location('r35',prior); r35=importlib.util.module_from_spec(spec);sys.modules['r35']=r35;spec.loader.exec_module(r35)
from r35 import *
# Sector bytes are arbitrary data, never emitted/interpreted as CPU instructions.
fileclusters=[5,11,17,23,29,35,41,47,53,59,65,71,77,83,89,95]
def payload(i):return bytes(((i*113+j*29+(j>>8)*41+(i>>3))&255) for j in range(512))
def lba_of(i):return DATA+(fileclusters[i//8]-2)*8+i%8
def overlay_fixture(size,present,truncate_chain=False):
 sectors=fixture('root')
 fat=bytearray(sectors[FAT]);fat[8:12]=p32(0xfffffff);fat[12:16]=p32(0xfffffff)
 needed=(size+4095)//4096
 needed=min(len(fileclusters),needed)
 for i,cl in enumerate(fileclusters[:needed]):
  fat[cl*4:(cl+1)*4]=p32(fileclusters[i+1] if i+1<needed and not(truncate_chain and i==1) else 0xfffffff)
 sectors[FAT]=sectors[FAT+FSZ]=bytes(fat)
 sectors[DATA]=bytes(sfn('EDGB','',attr=0x10,cluster=3,size=0))+bytes(480)
 sectors[DATA+8]=(bytes(sfn('GBOS','GB',cluster=fileclusters[0],size=size))+bytes(480)) if present else bytes(512)
 # only sectors containing file data, plus full final cluster to model slack
 for i in range(needed*8):sectors[lba_of(i)]=payload(i)
 return sectors

def run_case(model,case,size,present,fail_sector=None,truncate_chain=False):
 sectors=overlay_fixture(size,present,truncate_chain)
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
 def word(a):return int.from_bytes(mem(a,2),'little')
 def dword(a):return int.from_bytes(mem(a,4),'little')
 def store(a,b):
  for i,v in enumerate(b):write(g,a+i,v)
 try:
  for _ in range(20):
   if r.pc==0x100:break
   run(g)
  assert r.pc==0x100
  requests=[];errors=[];selectors=[];logical={};bank=None;selector=None;staged={};steps=0;calls=collections.Counter()
  @RT
  def rd(_g,a,v):
   if a<0x8000:return rom[a]
   if 0xa000<=a<0xb000 and bank is not None:
    if (bank,a) in staged:return staged[(bank,a)]
   if 0xa000<=a<0xc000:errors.append(('read',a,r.pc,bank));return 0
   return v
  @WT
  def wr(_g,a,v):
   nonlocal bank,selector
   if 0xc000<=a<0xe000:return True
   if a==0xbf00:selector=v;selectors.append((a,v));return False
   if a==0xbf80:
    if not ((selector==4 and v==3) or (selector==6 and v==0) or (selector==5 and 8<=v<=15)):errors.append(("unexpected selector",selector,v,r.pc))
    if selector==5:bank=v
    selectors.append((a,v));return False
   if 0x800<=a<0x8000 or a==0x201:
    if not(0x29a<=r.pc<=0x2c7):errors.append(('unexpected logical store',a,v,r.pc))
    logical[a]=v;return False
   errors.append(('write',a,v,r.pc));return False
  rdset(g,rd);wrset(g,wr)
  def ret(val):
   r.de=val;addr=word(r.sp);r.sp+=2;r.pc=addr
  def call(entry,args):
   nonlocal steps
   sp=0xdf00;end=0xc050
   store(sp,p16(end)+args);r.sp=sp;r.pc=entry;r.af=r.bc=r.de=r.hl=0
   for _ in range(1500000):
    assert not errors,errors[:10]
    if r.pc in (end,0x4b34):break
    if r.pc in (0x2664,0x2716,0x20df,0x23a5,0x1283,0x1342,0x0267,0x0246):calls[r.pc]+=1
    # All sector requests intercepted. Native open/mount/FAT/parser/read loop executes.
    if r.pc==0x1283:
     lba=dword(r.sp+2);dest=word(r.sp+6);count=word(r.sp+8)
     requests.append(dict(lba=lba,dest=dest,count=count,bank=bank,remain=word(0xc16c)))
     if fail_sector is not None and lba<=lba_of(fail_sector)<lba+count:
      ret(0xd3);continue
     if lba not in sectors or any(lba+i not in sectors for i in range(count)):
      ret(0xd2);continue
     data=b''.join(sectors[lba+i] for i in range(count))
     if 0xc000<=dest<=0xe000-len(data):store(dest,data)
     elif 0xa000<=dest<=0xb000-len(data):
      assert bank is not None and 8<=bank<=15,(bank,lba,dest,count)
      for i,v in enumerate(data):staged[(bank,dest+i)]=v
     else:raise AssertionError((lba,dest,count))
     ret(0);continue
    assert r.pc!=0x1342,'program-transfer reached'
    assert r.pc!=0x2d2e,'file growth reached'
    assert r.pc<0x8000,(hex(r.pc),case)
    run(g);steps+=1
   else:raise AssertionError(('time cap',hex(r.pc),case,r.sp))
   if r.pc==end:assert r.sp==sp+2,(r.sp,entry)
   return r.de&255
  store(0xd979,p16(0x1800));call(0x4cc4,p16(0xd7));assert r.de==0xd8a2
  m=call(0x1505,b'');assert m==0,(m,requests)
  # Exact allocation from stock 4BF1..4BF8.
  call(0x4cc4,p16(0xe5));record=r.de
  status=call(0x4c4c,p16(record));jump=(r.pc==0x4b34)
  if jump:
   assert len(staged)==32768 and len(logical)==30721 and logical[0x201]==1
   assert all(logical[i]==payload(i//512)[i%512] for i in range(0x800,0x8000))
   assert not any(a<0x800 for a in logical if a!=0x201)
   actual_status=None
  else:
   assert not logical
   actual_status=status
  return dict(model=model,case=case,size=size,present=present,fail_sector=fail_sector,truncate_chain=truncate_chain,open_load_return=actual_status,overlay_jump=jump,stop_pc=hex(r.pc),calls={hex(k):v for k,v in calls.items()},sector_requests=requests,staged_bytes=len(staged),logical_overlay_bytes=len(logical)-(1 if jump else 0),remaining_sectors=word(0xc16c),stock_steps=steps,selector_stores=selectors,actual_cartridge_writes=0,physical_access=False)
 finally:free(g);dealloc(g)

cases=[('missing',0,False,None,False),('short',32256,True,None,False),('one-byte-short',32767,True,None,False),('exact',32768,True,None,False),('larger',32769,True,None,False),('sd-error',32768,True,21,False),('truncated-chain',32768,True,None,True)]
if __name__=='__main__':
 out=[]
 for model in (517,2):
  for row in cases:
   result=run_case(model,*row);out.append(result)
   c=result['case']
   assert result['actual_cartridge_writes']==0
   if c=='missing':assert result['open_load_return']==0 and not result['overlay_jump'] and result['staged_bytes']==0
   elif c=='short':assert result['open_load_return']==0xf3 and not result['overlay_jump'] and result['staged_bytes']==28672
   elif c in ('one-byte-short','exact','larger'):
    assert result['overlay_jump'] and result['staged_bytes']==32768 and result['logical_overlay_bytes']==30720
    req=[q for q in result['sector_requests'] if q['dest']==0xa000]
    assert [(q['bank'],q['lba'],q['count']) for q in req]==[(8+i,lba_of(i*8),8) for i in range(8)]
   elif c=='sd-error':assert result['open_load_return']==0xd3 and not result['overlay_jump'] and result['staged_bytes']==8192
   elif c=='truncated-chain':
    assert result['open_load_return']==0xd2 and not result['overlay_jump'] and result['staged_bytes']==8192
    assert result['sector_requests'][-1]['lba']==2147484920
   print(result['model'],result['case'],result['open_load_return'],result['overlay_jump'],result['staged_bytes'],file=sys.stderr)
 print(json.dumps(dict(scope='stock native overlay open/load/restore with synthetic sector callback; no physical SD or cartridge access',capture_sha256=sha(rom),sameboy_sha256=sha(lib.read_bytes()),results=out),indent=2))
