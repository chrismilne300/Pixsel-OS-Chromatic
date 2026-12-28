"""Native CGB preview using archived Pocket Milo assembler. In-memory only."""
import sys,ctypes as c,hashlib,struct,json,importlib.util
from pathlib import Path
from PIL import Image
libfile,asmfile,coverpath,outpath,converter=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
assert sha(libfile.read_bytes())=='314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c'
assert sha(asmfile.read_bytes())=='cc51e9c8b8bdc1d2216ff0552b011f8bd7e9b154f1216a97df5f550f6e175848'
A=module(asmfile,'assembler').A
pxa=module(converter,'pxa');raw=coverpath.read_bytes()
pal,attrs,tiles=pxa.validate_pxa(raw)
a=A();a.r[0x100:0x104]=bytes([0xc3,0x50,1,0]);a.r[0x143]=0xc0
def io(reg,val):a.a(val);a.e(0xe0,reg)
def copy(src,dst,n):a.hl(src);a.de(dst);a.bc(n);a.call('copy')
a.e(0xf3,0x31,0xf0,0xdf);io(0x40,0);io(0x4f,0)
copy(0x4000,0x8000,1168);copy(0x4500,0x9800,1024)
io(0x4f,1);copy(0x4900,0x9800,1024);io(0x4f,0)
io(0x68,0x80);a.hl(0x4d00);a.e(6,64);a.label('palette')
a.e(0x2a,0xe0,0x69,5);a.jp('palette',0xc2)
io(0x42,0);io(0x43,0);io(0x40,0x91);a.label('done');a.jp('done')
a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.jp('copy',0xc2);a.e(0xc9)
for pos,name in a.fix:a.r[pos:pos+2]=struct.pack('<H',a.labels[name])
a.r[0x4000:0x4490]=bytes(16)+tiles
mp=bytearray(1024);at=bytearray(1024);X,Y=6,4
for y in range(9):
 for x in range(8):
  loc=(Y+y)*32+X+x;t=y*8+x;mp[loc]=t+1;at[loc]=attrs[t]+2
a.r[0x4500:0x4900]=mp;a.r[0x4900:0x4d00]=at
a.r[0x4d00:0x4d40]=struct.pack('<8H',0x18c6,0,0,0,0,0,0,0)+pal
lib=c.CDLL(str(libfile));P=c.c_void_p;U8=c.c_uint8;U16=c.c_uint16
def fn(name,r,*args):
 f=getattr(lib,name);f.restype=r;f.argtypes=args;return f
gb=fn('GB_init',P,P,c.c_int)(fn('GB_alloc',P)(),0x205)
pix=(c.c_uint32*(160*144))();fn('GB_set_pixels_output',None,P,P)(gb,pix)
RGB=c.CFUNCTYPE(c.c_uint32,P,U8,U8,U8)
@RGB
def rgb(_g,r,g,b):return (r<<16)|(g<<8)|b
fn('GB_set_rgb_encode_callback',None,P,RGB)(gb,rgb)
fn('GB_set_color_correction_mode',None,P,c.c_int)(gb,0)
fn('GB_set_turbo_mode',None,P,c.c_bool,c.c_bool)(gb,True,True)
image=c.create_string_buffer(bytes(a.r));fn('GB_load_rom_from_buffer',None,P,P,c.c_size_t)(gb,image,32768)
boot=bytearray(0x900);boot[0xfc:0x100]=bytes([0x3e,0x11,0xe0,0x50])
bootbuf=c.create_string_buffer(bytes(boot));fn('GB_load_boot_rom_from_buffer',None,P,P,c.c_size_t)(gb,bootbuf,len(boot))
run=fn('GB_run_frame',c.c_uint64,P)
for _ in range(12):run(gb)
class Reg(c.Structure):_fields_=[(r,U16) for r in ('af','bc','de','hl','sp','pc')]
r=fn('GB_get_registers',c.POINTER(Reg),P)(gb).contents
assert a.labels['done']<=r.pc<=a.labels['done']+3,(hex(r.pc),a.labels)
im=Image.new('RGB',(160,144));im.putdata([((v>>16)&255,(v>>8)&255,v&255) for v in pix])
expect=pxa.decode_pxa(raw);actual=im.crop((X*8,Y*8,X*8+64,Y*8+72))
deltas=[max(abs(b-c) for b,c in zip(p,q)) for p,q in zip(expect.getdata(),actual.getdata())]
assert max(deltas)<=1,(max(deltas),sum(d>1 for d in deltas))
im.resize((480,432),Image.Resampling.NEAREST).save(outpath)
print(json.dumps(dict(cover_sha256=sha(raw),sameboy_sha256=sha(libfile.read_bytes()),assembler_sha256=sha(asmfile.read_bytes()),preview_pixels=4608,pixel_mismatch_over_one=sum(d>1 for d in deltas),max_channel_delta=max(deltas),physical_access=False,executable_exported=False),indent=2))
fn('GB_free',None,P)(gb);fn('GB_dealloc',None,P)(gb)
