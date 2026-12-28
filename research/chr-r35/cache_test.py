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
def test(model,case):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 b=C.create_string_buffer(rom);load(g,b,len(rom))
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 def store(a,b):
  for i,v in enumerate(b):write(g,a+i,v)
 store(0xc15a,bytes.fromhex('a2d6a2d4a2c4') if case!='badptr' else bytes(6));store(0xc157,bytes([5,0]))
 store(0xc136,bytes.fromhex('10050000') if case!='badtag' else b'\xff'*4)
 sector=(entry('ALPHA','GB')+entry('HIDDEN','GB',2)+entry('BETA','GBC')+entry('FOLDER','GB',16)+entry('NOTROM','TXT')+bytes(32*11)) if case!='empty' else bytes(512)
 if case=='full':sector=b''.join(entry('GAME%04d'%i,'GB') for i in range(16))
 store(0xd6a2,sector);writes=[];reads=[]
 @WT
 def wr(_g,a,v):
  if a<0x8000 or 0xa000<=a<0xc000:writes.append(a);return False
  return True
 @RT
 def rd(_g,a,v):
  if 0xa000<=a<0xc000:reads.append(a)
  return v
 wrset(g,wr);rdset(g,rd)
 for i in range(200000):
  if r.pc==0x351:break
  run(g)
 else:raise AssertionError(hex(r.pc))
 assert not writes and not reads,(writes,reads)
 # Run into visible frame, then read tile map in VBlank.
 for _ in range(20000):
  run(g)
  if read(g,0xff44)==145:break
 lines=[''.join(chr(read(g,0x9800+i*32+k)) for k in range(20)).rstrip() for i in range(18)]
 assert lines[0]=='PIXSEL R35C CACHE' and lines[1]=='NO LIVE SD ACCESS',lines
 expected={'valid':['ALPHA   .GB','BETA    .GBC'],'badptr':['NO STOCK CACHE'],'badtag':['NO STOCK CACHE'],'empty':['NO GB/GBC ALIASES'],'full':['GAME%04d.GB'%i for i in range(16)]}[case]
 assert lines[2:2+len(expected)]==expected,(lines,expected)
 if case=='valid' and model==517:
  fn('GB_set_turbo_mode',None,P,C.c_bool,C.c_bool)(g,False,False)
  runframe=fn('GB_run_frame',C.c_ulong,P)
  for _ in range(5):runframe(g)
  im=Image.frombytes('RGBA',(160,144),bytes(pix),'raw','BGRA');im.resize((480,432),Image.Resampling.NEAREST).save('/tmp/r35-cache/preview.png')
 free(g);dealloc(g);return dict(model=model,case=case,lines=lines,cart_writes=len(writes),external_ram_reads=len(reads))
result=[test(m,k) for m in (2,517) for k in ('valid','badptr','badtag','empty','full')]
print(json.dumps(dict(rom_sha256=hashlib.sha256(rom).hexdigest(),physical_access=False,results=result),indent=2))
