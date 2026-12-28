import sys,hashlib,json,pathlib,types
P=pathlib.Path
_,r35,r36,cap,lib,gb=sys.argv
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
assert sha(r35)=='3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8'
assert sha(r36)=='4842df2bf3b6464eb08f51a00b5d49730c4fe7a2f129b58148405c735b8a6b68'
versions={'b1524504907ebf8539d3a8fa268a40212b8e1257d3f2e1bac683d5a190706c59':'R36C','a9f121c8b4d59adff8fd3659468a0fc0da2cf1e7d51669d3b3aeceeeed22acf7':'R37C'}
version=versions[sha(gb)]
s=P(r35).read_text()
a="  if case=='fault':assert s==0xd3"
assert s.count(a)==1
s=s.replace(a,"  after_scan=mem(0xc12a,0xd8a2-0xc12a)\n"+a)
a="  return dict(model=model,case=case,"
assert s.count(a)==1
s=s.replace(a,"  return dict(after_scan=after_scan.hex(),after_materialize=mem(0xc12a,0xd8a2-0xc12a).hex(),model=model,case=case,")
def mod(name,src,args):
 m=types.ModuleType(name);sys.argv=args;exec(compile(src,name,'exec'),m.__dict__);return m
native=mod('native_r35',s,[r35,cap,lib])
viewer=mod('viewer_r36',P(r36).read_text().split('def test(case):')[0],[r36,gb,lib])
C=viewer.C
def run_view(snapshot):
 v=viewer;g=v.init(v.alloc(),517);pix=(C.c_uint32*(160*144))()
 v.setpix(g,pix);v.setrgb(g,v.rgb);v.turbo(g,True,True)
 b=C.create_string_buffer(v.rom);v.load(g,b,len(v.rom))
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
 bb=C.create_string_buffer(bytes(boot));v.bootload(g,bb,256);r=v.reg(g).contents
 try:
  for _ in range(20):
   if r.pc==0x100:break
   v.run(g)
  assert r.pc==0x100
  for i,x in enumerate(snapshot):v.write(g,0xc12a+i,x)
  writes=[];reads=[]
  @v.WT
  def wr(_g,a,x):
   if a<0x8000 or 0xa000<=a<0xc000 or 0xc12a<=a<=0xc179 or 0xc4a2<=a<=0xd8a1 or a==0xff70:
    writes.append((a,x));return False
   return True
  @v.RT
  def rd(_g,a,x):
   if 0xa000<=a<0xc000:reads.append(a)
   return x
  v.wrset(g,wr);v.rdset(g,rd)
  frame=v.fn('GB_run_frame',C.c_ulong,v.P)
  for _ in range(15):frame(g)
  for _ in range(100000):
   v.run(g)
   if v.read(g,0xff44)==145 and v.read(g,0xff4f)&1==0:break
  else:raise AssertionError('VBlank timeout')
  lines=[''.join(chr(v.read(g,0x9800+i*32+k)) for k in range(20)).rstrip() for i in range(18)]
  assert lines[:2]==['PIXSEL '+version+' CACHE','NO LIVE SD ACCESS'],lines
  assert not writes and not reads,(writes,reads)
  def wram(a,n):return bytes(v.read(g,a+i) for i in range(n))
  count=int.from_bytes(wram(0xc157,2),'little');tag=int.from_bytes(wram(0xc136,4),'little')
  names=[lines[i] for i in (3,5,7,9,11,13) if lines[i]]
  return dict(count=count,tag=tag,displayed=names,status_line=lines[4],attempted_protected_writes=len(writes),external_reads=len(reads),cache_sector_sha256=hashlib.sha256(wram(0xd6a2,512)).hexdigest())
 finally:v.free(g);v.dealloc(g)
results=[]
for case in ('root','chain','fault'):
 stock=native.replay(517,case)
 for stage in ('after_scan','after_materialize'):
  wr=bytes.fromhex(stock[stage]);tag=int.from_bytes(wr[0xc136-0xc12a:0xc13a-0xc12a],'little')
  actual=wr[0xd6a2-0xc12a:0xd8a2-0xc12a];expected=native.fixture(case).get(tag,b'')
  result=run_view(wr)
  result.update(case=case,stage=stage,stock_scan_status=stock['scan_status'],sector_matches_tag=actual==expected,locators=stock['locators'])
  results.append(result)
print(json.dumps(dict(scope='Native scanner to " + version + " WRAM bridge, synthetic sectors, no physical access',r35_sha256=sha(r35),r36_test_sha256=sha(r36),rom_sha256=sha(gb),results=results),indent=2))
for r in results:
 if r['case']=='root':assert r['displayed']==['BETA.GBC','LAST HOME.GB'],r
 elif r['case']=='chain':assert r['displayed']==['CHAINED.GB'],r
 else:assert r['stock_scan_status']==0xd3 and not r['sector_matches_tag'] and (('ALPHA.GB' in r['displayed']) if version=='R36C' else not r['displayed']),r
