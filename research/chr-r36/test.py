import ctypes as C,sys,hashlib,json
from pathlib import Path
from PIL import Image
U8=C.c_uint8;U16=C.c_uint16;P=C.c_void_p
class R(C.Structure):_fields_=[(n,U16) for n in ('af','bc','de','hl','sp','pc')]
WT=C.CFUNCTYPE(C.c_bool,P,U16,U8);RT=C.CFUNCTYPE(U8,P,U16,U8);RGB=C.CFUNCTYPE(C.c_uint32,P,U8,U8,U8)
rom=Path(sys.argv[1]).read_bytes();lib=Path(sys.argv[2]);assert hashlib.sha256(lib.read_bytes()).hexdigest()=='314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c'
h=C.CDLL(str(lib))
def fn(n,r,*a):f=getattr(h,n);f.restype=r;f.argtypes=a;return f
alloc=fn('GB_alloc',P);init=fn('GB_init',P,P,C.c_int);load=fn('GB_load_rom_from_buffer',None,P,P,C.c_size_t);bootload=fn('GB_load_boot_rom_from_buffer',None,P,P,C.c_size_t);reg=fn('GB_get_registers',C.POINTER(R),P);run=fn('GB_run',C.c_uint8,P);read=fn('GB_read_memory',U8,P,U16);write=fn('GB_write_memory',None,P,U16,U8);wrset=fn('GB_set_write_memory_callback',None,P,WT);rdset=fn('GB_set_read_memory_callback',None,P,RT);free=fn('GB_free',None,P);dealloc=fn('GB_dealloc',None,P);turbo=fn('GB_set_turbo_mode',None,P,C.c_bool,C.c_bool);setpix=fn('GB_set_pixels_output',None,P,P);setrgb=fn('GB_set_rgb_encode_callback',None,P,RGB)
@RGB
def rgb(g,r,gc,b):return 0xff000000|(r<<16)|(gc<<8)|b
def entry(n,ext,attr=32):
 b=bytearray(32);b[:11]=n.encode().ljust(8)+ext.encode().ljust(3);b[11]=attr;return bytes(b)

def lfn(s,alias):
 c=0
 for x in alias[:11]:c=((c>>1)|(c<<7)&255)+x&255
 units=list(s.encode())+[0];units+= [65535]*((-len(units))%13)
 out=[]
 for i in range(len(units)//13):
  b=bytearray(32);b[0]=i+1|(0x40 if i==len(units)//13-1 else 0);b[11]=15;b[13]=c
  for o,v in zip((1,3,5,7,9,14,16,18,20,22,24,28,30),units[i*13:i*13+13]):b[o:o+2]=v.to_bytes(2,'little')
  out.insert(0,bytes(b))
 return b''.join(out)
def test(case):
 g=init(alloc(),517);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 b=C.create_string_buffer(rom);load(g,b,len(rom))
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 def store(a,b):
  for i,v in enumerate(b):write(g,a+i,v)
 store(0xc15a,bytes.fromhex('a2d6a2d4a2c4') if case!='badptr' else bytes(6))
 count=1024 if case=='max' else 5
 store(0xc157,count.to_bytes(2,'little'));store(0xc136,bytes.fromhex('10050000') if case!='badtag' else b'\xff'*4)
 for i in range(count):store(0xc4a2+i*4,((0x510 if i%2==0 else 0x500)*16+i%16).to_bytes(4,'little'))
 alias=entry('LONGNA~1','GBC')
 if case in ('long','badlfn'):
  l=bytearray(lfn('Long filename demo.gbc',alias))
  if case=='badlfn':l[13]^=1
  sector=bytes(l)+alias+entry('ALPHA','GB')
 elif case=='full':sector=b''.join(entry('GAME%04d'%i,'GB') for i in range(16))
 elif case=='empty':sector=b''
 else:sector=entry('ALPHA','GB')+entry('BETA','GBC')+entry('FOLDER','GB',16)
 store(0xd6a2,sector.ljust(512,b'\0'));writes=[];reads=[]
 @WT
 def wr(_g,a,v):
  if a<0x8000 or 0xa000<=a<0xc000 or 0xc12a<=a<=0xc179 or 0xc4a2<=a<=0xd8a1 or a==0xff70:
   writes.append((a,v));return False
  return True
 @RT
 def rd(_g,a,v):
  if 0xa000<=a<0xc000:reads.append(a)
  return v
 wrset(g,wr);rdset(g,rd)
 runframe=fn('GB_run_frame',C.c_ulong,P)
 def frames(n):
  for _ in range(n):runframe(g)
 def lines():
  for _ in range(100000):
   run(g)
   if read(g,0xff44)==145 and read(g,0xff4f)&1==0:break
  return [''.join(chr(read(g,0x9800+i*32+k)) for k in range(20)).rstrip() for i in range(18)]
 frames(60 if case=='max' else 12);l=lines()
 assert l[0]=='PIXSEL R36C CACHE' and l[1]=='NO LIVE SD ACCESS',(case,l,hex(r.pc))
 expected={'long':'Long filename demo.g','badlfn':'LONGNA~1.GBC','full':'GAME0000.GB','empty':'NO GB/GBC ALIASES','valid':'ALPHA.GB','max':'ALPHA.GB'}
 if case in ('badptr','badtag'):assert l[4]=='NO STOCK CACHE',l
 elif case=='empty':assert l[4]==expected[case],l
 else:assert l[3]==expected[case],l
 if case=='long':assert l[4]=='bc',l
 if case=='full':
  key=fn('GB_set_key_state',None,P,C.c_int,C.c_bool);key(g,0,True);frames(4);key(g,0,False);frames(4);assert lines()[3]=='GAME0006.GB',lines()
 if case in ('valid','max','long'):
  key=fn('GB_set_key_state',None,P,C.c_int,C.c_bool);key(g,4,True);frames(4);key(g,4,False);frames(4);info=lines()
  assert info[3]=='STOCK CACHE INFO',info
  assert info[6]==('%04X'%count) and info[9]=='00000510' and info[12]==('%04X'%((count+1)//2)),info
  if case=='long':assert info[15]=='02   01',info
  key(g,5,True);frames(4);key(g,5,False);frames(4);assert lines()[3]==expected[case],lines()
 assert not writes and not reads,(writes,reads)
 if case=='long':
  turbo(g,False,False);frames(5)
  Image.frombytes('RGBA',(160,144),bytes(pix),'raw','BGRA').resize((480,432),Image.Resampling.NEAREST).save('/tmp/r36/preview.png')
 free(g);dealloc(g)
 return dict(case=case,lines=l,blocked_writes=writes,external_ram_reads=reads)
result=[test(k) for k in ('valid','long','badlfn','badptr','badtag','empty','full','max')]
print(json.dumps(dict(rom_sha256=hashlib.sha256(rom).hexdigest(),physical_access=False,results=result),indent=2))
