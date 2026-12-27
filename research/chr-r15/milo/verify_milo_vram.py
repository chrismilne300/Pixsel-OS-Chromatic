#!/usr/bin/env python3
import ctypes as c, pathlib, sys, hashlib,json, collections
from PIL import Image
D=pathlib.Path(sys.argv[3]);D.mkdir(parents=True,exist_ok=True)
rom=pathlib.Path(sys.argv[2])
image=rom.read_bytes()
assert hashlib.sha256(image).hexdigest()=='364d4152acd019a2c2163bd57927479799d9ed4847b4b529c367b1544401dc5a'
lib=c.CDLL(sys.argv[1]); P=c.c_void_p
def f(name,restype,*types):
 v=getattr(lib,name);v.restype=restype;v.argtypes=types;return v
alloc=f('GB_alloc',P);init=f('GB_init',P,P,c.c_int);load=f('GB_load_rom',c.c_int,P,c.c_char_p)
bootload=f('GB_load_boot_rom_from_buffer',None,P,P,c.c_size_t)
frame=f('GB_run_frame',c.c_uint64,P);read=f('GB_read_memory',c.c_uint8,P,c.c_uint16)
key=f('GB_set_key_state',None,P,c.c_int,c.c_bool)
f('GB_set_turbo_mode',None,P,c.c_bool,c.c_bool)
rgb_t=c.CFUNCTYPE(c.c_uint32,P,c.c_uint8,c.c_uint8,c.c_uint8)
rgb_set=f('GB_set_rgb_encode_callback',None,P,rgb_t);pixset=f('GB_set_pixels_output',None,P,P);direct=f('GB_get_direct_access',P,P,c.c_int,c.POINTER(c.c_size_t),c.POINTER(c.c_uint16))
@rgb_t
def rgb(g,r,gg,b):return (r<<16)|(gg<<8)|b
g=init(alloc(),0x205)
assert load(g,str(rom).encode())==0
boot=bytearray(0x900);boot[0xfc:0x100]=bytes.fromhex('3e11e050')
bootbuf=c.create_string_buffer(bytes(boot));bootload(g,bootbuf,len(boot))
pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb);lib.GB_set_turbo_mode(g,True,True)
for i in range(340):frame(g)
print('home',hex(read(g,0xff40)),flush=True)
key(g,7,True)
for i in range(4):frame(g)
key(g,7,False)
for i in range(40):frame(g)
print('menu',hex(read(g,0xff40)),flush=True)
assert read(g,0xff40)==0x99
pixbytes=bytes(v for p in pix for v in (p>>16&255,p>>8&255,p&255))
Image.frombytes('RGB',(160,144),pixbytes).save(D/'milo_menu_native.png')
size=c.c_size_t();bank=c.c_uint16();ptr=direct(g,3,c.byref(size),c.byref(bank))
vram=c.string_at(ptr,size.value)
assert len(vram)==0x4000
data=vram[0x2a00:0x2f60]  # A0 to F5, VRAM bank 1
assert len(data)==1376
print('font source offset',image.find(data),flush=True)
chars={c:0xa1+i for i,c in enumerate('WAITNGFORPHBCDELMSUVYKX0123456789/?')}
chars.update({' ':0xa0,'J':0xc4,'Q':0xc5,'Z':0xc6,'-':0xc7,'^':0xc8,'_':0xc9,'<':0xca,'>':0xcb})
chars.update({c:0xcc+i for i,c in enumerate('abcdefghijklmnopqrstuvwxyz')})
tiles={}
for char,idx in chars.items():
 v=vram[0x2000+idx*16:0x2000+idx*16+16]
 pixels=[((v[j]>>(7-x))&1)+2*((v[j+1]>>(7-x))&1) for j in range(0,16,2) for x in range(8)]
 tiles[char]={'index':idx,'bytes_hex':v.hex(),'palette_indices':dict(collections.Counter(pixels))}
print('sample A',tiles['A'],'exact source offset',hex(0xb9a2+16*(tiles['A']['index']-0xa0)))
(D/'milo_font_native.json').write_text(json.dumps(tiles,indent=2)+'\n')
# ROM search exact contiguous raw bytes, including corner/control tiles.
data=vram[0x2a00:0x3000];offs=image.find(data)
assert offs==0xb9a2 and data==image[0xb9a2:0xbfa2]
assert hashlib.sha256(data).hexdigest()=='4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c'
print('A0-FF source offset',hex(offs), 'size',len(data),'sha256',hashlib.sha256(data).hexdigest(),flush=True)
(D/'milo_tiles_A0_FF.bin').write_bytes(data)

f('GB_dealloc',None,P)(g)
