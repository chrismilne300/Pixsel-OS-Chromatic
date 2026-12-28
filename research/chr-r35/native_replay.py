"""Owner capture native stock mount/scanner/materializer, private callback simulation only.
No physical device I/O or firmware output. Vendor capture supplied locally and SHA pinned.
"""
import ctypes as C,sys,hashlib,json,collections
from pathlib import Path
U8=C.c_uint8; U16=C.c_uint16; P=C.c_void_p
class R(C.Structure):_fields_=[(n,U16) for n in ('af','bc','de','hl','sp','pc')]
RT=C.CFUNCTYPE(U8,P,U16,U8);WT=C.CFUNCTYPE(C.c_bool,P,U16,U8);RGB=C.CFUNCTYPE(C.c_uint32,P,U8,U8,U8)
def sha(b):return hashlib.sha256(b).hexdigest()
rom=Path(sys.argv[1]).read_bytes();lib=Path(sys.argv[2]);assert sha(rom)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd';assert sha(lib.read_bytes())=='314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c'
h=C.CDLL(str(lib));
def fn(n,r,*a):f=getattr(h,n);f.restype=r;f.argtypes=a;return f
alloc=fn('GB_alloc',P);init=fn('GB_init',P,P,C.c_int);load=fn('GB_load_rom_from_buffer',None,P,P,C.c_size_t);bootload=fn('GB_load_boot_rom_from_buffer',None,P,P,C.c_size_t);reg=fn('GB_get_registers',C.POINTER(R),P);run=fn('GB_run',C.c_uint8,P);read=fn('GB_read_memory',U8,P,U16);write=fn('GB_write_memory',None,P,U16,U8);rdset=fn('GB_set_read_memory_callback',None,P,RT);wrset=fn('GB_set_write_memory_callback',None,P,WT);free=fn('GB_free',None,P);dealloc=fn('GB_dealloc',None,P);turbo=fn('GB_set_turbo_mode',None,P,C.c_bool,C.c_bool);setpix=fn('GB_set_pixels_output',None,P,P);setrgb=fn('GB_set_rgb_encode_callback',None,P,RGB)
@RGB
def rgb(g,r,gc,b):return 0xff000000|(r<<16)|(gc<<8)|b
# Fixture image partition geometry, two FAT copies, 8 sectors per cluster, root cluster 2.
BASE=64;RES=32;FSZ=600;FAT=BASE+RES;DATA=FAT+2*FSZ;SECTORS=600000
p16=lambda x:x.to_bytes(2,'little'); p32=lambda x:x.to_bytes(4,'little')
def sfn(name,ext='GB',attr=0x20,cluster=8,size=32768):
 b=bytearray(32);b[:11]=name.encode().ljust(8,b' ')+ext.encode().ljust(3,b' ');b[11]=attr;b[20:22]=p16(cluster>>16);b[26:28]=p16(cluster&65535);b[28:32]=p32(size);return b
def lfn(name,alias):
 out=[];raw=name.encode('utf-16le')+b'\0\0';raw=raw.ljust(((len(raw)+25)//26)*26,b'\xff');n=len(raw)//26;check=0
 for b in alias[:11]:check=((check>>1)|((check&1)<<7));check=(check+b)&255
 for i in reversed(range(n)):
  chunk=raw[i*26:(i+1)*26];r=bytearray(32);r[0]=i+1|(0x40 if i==n-1 else 0);r[11]=0xf;r[13]=check;r[1:11]=chunk[:10];r[14:26]=chunk[10:22];r[28:32]=chunk[22:26];out.append(r)
 return out+[alias]
def fixture(case):
 mbr=bytearray(512);mbr[450]=0xc;mbr[454:458]=p32(BASE);mbr[458:462]=p32(SECTORS);mbr[510:]=b'\x55\xaa'
 bpb=bytearray(512);bpb[:3]=b'\xeb\x58\x90';bpb[3:11]=b'PIXSEL35';bpb[11:13]=p16(512);bpb[13]=8;bpb[14:16]=p16(RES);bpb[16]=2;bpb[21]=0xf8;bpb[28:32]=p32(BASE);bpb[32:36]=p32(SECTORS);bpb[36:40]=p32(FSZ);bpb[44:48]=p32(2);bpb[64]=0x80;bpb[66]=0x29;bpb[71:82]=b'PIXSEL CARD';bpb[82:90]=b'FAT32   ';bpb[510:]=b'\x55\xaa'
 fat=bytearray(512);fat[:8]=p32(0xffffff8)+p32(0xfffffff);fat[8:12]=p32(5 if case=='chain' else 0xfffffff);fat[20:24]=p32(0xfffffff)
 deleted=bytearray(sfn('DELETED'));deleted[0]=0xe5
 entries=[sfn('ALPHA'),deleted,sfn('HIDDEN',attr=2),sfn('LABEL','',attr=8),sfn('SUBDIR','',attr=0x10,cluster=9,size=0)]
 entries.extend(lfn('PIXSEL LAB.GBC',sfn('PIXSEL~1','GBC',cluster=10,size=65536)))
 # Continue to next root sector without terminating, intentionally only deleted fillers.
 while len(entries)<16:entries.append(deleted)
 entries.append(sfn('BETA','GBC',cluster=11,size=65536)); entries+=lfn('LAST HOME.GB',sfn('LASTHO~1',cluster=12));
 if case=='chain':
  while len(entries)<128:entries.append(deleted)
  entries.append(sfn('CHAINED','GB',cluster=13))
 entries.append(bytearray(32));buf=b''.join(entries);buf=buf.ljust(((len(buf)+511)//512)*512,b'\0')
 return {0:bytes(mbr),BASE:bytes(bpb),FAT:bytes(fat),FAT+FSZ:bytes(fat),**{DATA+(i if i<8 else i+16):buf[i*512:(i+1)*512] for i in range(len(buf)//512)}}

def replay(model,case):
 sectors=fixture(case); g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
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
  requests=[]; errors=[];blocked=[];pcs=collections.Counter();allocs=[]; steps=0
  # All CPU instructions are from exact owner capture except function entry interception.
  code=((0x1505,0x20df),(0x292b,0x295f),(0x4cc4,0x4d02),(0x6419,0x6480))
  def allowed(a):return any(lo<=a<hi for lo,hi in code)
  @RT
  def rd(_g,a,v):
   if allowed(a):return rom[a]
   if a<0x8000 or 0xa000<=a<0xc000:errors.append(('unapproved read',hex(a),hex(r.pc)));return 0
   return v
  @WT
  def wr(_g,a,v):
   if 0xc000<=a<0xe000:return True
   blocked.append((a,v,r.pc));errors.append(('unapproved write',hex(a),hex(r.pc)));return False
  rdset(g,rd);wrset(g,wr)
  def ret(val):
   r.de=val;addr=word(r.sp);r.sp+=2;r.pc=addr
  def call(entry,args):
   nonlocal steps
   sp=0xdf00;end=0xc050
   store(sp,p16(end)+args);r.sp=sp;r.pc=entry;r.af=r.bc=r.de=r.hl=0
   for _ in range(500000):
    assert not errors,errors[:10]
    if r.pc==end:break
    if r.pc==0x4cc4:
     n=word(r.sp+2);ptr=0xc179+word(0xd979)-n;assert n==[0xd7,512,512,4096][len(allocs)];allocs.append((n,ptr))
    if r.pc==0x1283:
     lba=dword(r.sp+2);dest=word(r.sp+6);count=word(r.sp+8);assert count==1 and dest in [0xd6a2,0xd4a2];requests.append((lba,dest,count));
     if case=='fault' and lba==DATA+1:ret(0xd3);continue
     assert lba in sectors,('unexpected sector',lba,requests);store(dest,sectors[lba]);ret(0);continue
    assert allowed(r.pc),hex(r.pc)
    pcs[r.pc]+=1;run(g);steps+=1
   else:raise AssertionError(('time cap',hex(r.pc)))
   assert r.sp==sp+2,(hex(r.sp),hex(sp),hex(entry))
   return r.de&255
  # Native allocator initialized as stock startup; 0xD7 pre-mount GUI reservation.
  store(0xd979,p16(0x1800));call(0x4cc4,p16(0xd7));assert r.de==0xd8a2
  # Native mount: only sector provider replaced boundary.
  m=call(0x1505,b'');assert m==0,(m,requests,mem(0xc12a,0x36).hex());assert word(0xc15a)==0xd6a2 and word(0xc15c)==0xd4a2 and word(0xc15e)==0xc4a2
  assert dword(0xc142)==DATA and dword(0xc146)==DATA and dword(0xc12e)==FAT and mem(0xc14c,1)==b'\x08' and mem(0xc14e,1)==b'\x03'
  # Verify native scanner count/locator values against independent expected names.
  s=call(0x1892,p32(0));n=word(0xc157);locs=[dword(0xc4a2+i*4) for i in range(n)];rows=[]
  if case=='fault':assert s==0xd3 and n==3,(s,n,locs,requests)
  else:
   assert s==0 and n==(6 if case=='chain' else 5),(s,n,locs,requests)
   for loc in locs:
    dest=0xc3bd;store(dest,b'\xa5'*0xe5);v=call(0x1d0b,p32(loc)+p16(dest));assert v==0,(loc,v,requests)
    raw=mem(dest,0xe5);name=raw.split(b'\0',1)[0].decode('ascii');rows.append({'name':name,'locator':f'{loc:08x}','attribute':raw[0xe4],'cluster':int.from_bytes(raw[0xdc:0xe0],'little'),'size':int.from_bytes(raw[0xe0:0xe4],'little')})
   expected=['ALPHA   GB ','SUBDIR     ','PIXSEL LAB.GBC','BETA    GBC','LAST HOME.GB']+(['CHAINED GB '] if case=='chain' else [])
   assert [x['name'] for x in rows]==expected,rows
   assert [(x['attribute'],x['cluster'],x['size']) for x in rows]==[(0,8,32768),(16,9,0),(0,10,65536),(0,11,65536),(0,12,32768)]+([(0,13,32768)] if case=='chain' else []),rows
   assert locs==[(DATA<<4)+i for i in (0,4,5,16,17)]+([(DATA+24)<<4] if case=='chain' else []),locs
   assert (FAT,0xd4a2,1) in requests if case=='chain' else (FAT,0xd4a2,1) not in requests
   assert ((DATA+24,0xd6a2,1) in requests)==(case=='chain')
   if case=='chain':assert (DATA+8,0xd6a2,1) not in requests

  return dict(model=model,case=case,mount_status=m,scan_status=s,root_lba=DATA,allocator_requests=allocs,sector_requests=requests,locators=[f'{loc:08x}' for loc in locs],rows=rows,count=n,stock_instruction_steps=steps,distinct_stock_pcs=len(pcs),attempted_cart_writes=len(blocked),effective_cart_writes=0,physical_access=False)
 finally:free(g);dealloc(g)
if __name__=='__main__':
 result=[]
 for model in (2,517):
  for case in ('root','chain','fault'):
   result.append(replay(model,case));print(result[-1],file=sys.stderr)
 print(json.dumps({'scope':'Native stock FAT32 allocator+mount+scanner+materializer; synthetic sector provider intercepted; no firmware output or physical access','capture_sha256':sha(rom),'sameboy_sha256':sha(lib.read_bytes()),'results':result},indent=2))
