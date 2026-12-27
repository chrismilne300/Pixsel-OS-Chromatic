#!/usr/bin/env python3
"""Offline SameBoy test with injected WRAM fixtures, not hardware measurements."""
import argparse, ctypes as c, hashlib, zlib, json, zipfile
from collections import Counter
from pathlib import Path
from PIL import Image
ap=argparse.ArgumentParser()
ap.add_argument('lib',type=Path);ap.add_argument('rom',type=Path);ap.add_argument('owner_archive',type=Path)
ap.add_argument('--out',type=Path,default=Path(__file__).parent/'evidence')
args=ap.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
def sha(x):return hashlib.sha256(x).hexdigest()
assert sha(args.lib.read_bytes())=='dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879'
assert sha(args.owner_archive.read_bytes())=='c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455'
with zipfile.ZipFile(args.owner_archive) as z:
    vendor=z.read('EDGB/GBOS.GB')
assert sha(vendor)=='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
stub=vendor[0x05C6:0x06C6];assert len(stub)==256 and zlib.crc32(stub)==0xee9f73db and zlib.crc32(stub[:16])==0x3de6e51b
lib=c.CDLL(str(args.lib.resolve()));P=c.c_void_p
def f(n,r,*t):
    v=getattr(lib,n);v.restype=r;v.argtypes=t;return v
alloc=f('GB_alloc',P);init=f('GB_init',P,P,c.c_int);load=f('GB_load_rom',c.c_int,P,c.c_char_p)
bootload=f('GB_load_boot_rom_from_buffer',None,P,P,c.c_size_t)
frame=f('GB_run_frame',c.c_uint64,P);read=f('GB_read_memory',c.c_uint8,P,c.c_uint16)
write=f('GB_write_memory',None,P,c.c_uint16,c.c_uint8)
turbo=f('GB_set_turbo_mode',None,P,c.c_bool,c.c_bool)
rgb_t=c.CFUNCTYPE(c.c_uint32,P,c.c_uint8,c.c_uint8,c.c_uint8)
rgb_set=f('GB_set_rgb_encode_callback',None,P,rgb_t)
pixset=f('GB_set_pixels_output',None,P,P)
free=f('GB_free',None,P);dealloc=f('GB_dealloc',None,P)
write_t=c.CFUNCTYPE(c.c_bool,P,c.c_uint16,c.c_uint8);write_set=f('GB_set_write_memory_callback',None,P,write_t)
is_cgb=f('GB_is_cgb_in_cgb_mode',c.c_bool,P)
@rgb_t
def rgb(g,r,gg,b):return (r<<16)|(gg<<8)|b
rom=args.rom.read_bytes();assert len(rom)==32768 and rom[0x147:0x14A]==bytes(3)
assert rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255
assert int.from_bytes(rom[0x14e:0x150],'big')==(sum(rom[:0x14e])+sum(rom[0x150:]))&65535
assert stub not in rom
receipt={'rom':args.rom.name,'rom_sha256':sha(rom),'sameboy_lib_sha256':sha(args.lib.read_bytes()),'sameboy_commit':'ea667ad79aa28409f034b1fd6da7304e1844750d','fixtures':'host-injected bytes at C000-C0FF only, not code execution; host archive not present in released ROM','results':[]}
for model,num in [('dmg',2),('cgb',0x205)]:
    for name,data in [('match',stub),('different',bytes(range(256))),('prefix-only',stub[:16]+bytes([stub[16]^1])+stub[17:])]:
        g=init(alloc(),num);assert load(g,str(args.rom.resolve()).encode())==0
        boot=bytearray(0x900 if model=='cgb' else 256);code=bytearray([0xAF,0xE0,0x40,0xE0,0x4C])
        if model=='cgb':
            for reg in (0x68,0x6A):
                code+=bytes([0x3E,0x80,0xE0,reg])
                for v in (0xFF,0x7F,0xB5,0x56,0x4A,0x29,0,0):code+=bytes([0x3E,v,0xE0,reg+1])
            code+=bytes([0x3E,4,0xE0,0x4C])
        code+=bytes([0x21,0xC6,0x06,0x11,0x00,0xC0,0x01,0x42,0x99,0xC3,0xFC,0])
        boot[:len(code)]=code;boot[0xFC:0x100]=bytes([0x3E,1,0xE0,0x50])
        buf=c.create_string_buffer(bytes(boot));bootload(g,buf,len(boot))
        for i,v in enumerate(data):write(g,0xC000+i,v)
        assert bytes(read(g,0xC000+i) for i in range(256))==data
        writes=Counter()
        @write_t
        def record(_g,address,value):
            writes[address]+=1;return True
        write_set(g,record)
        pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb);turbo(g,True,True)
        for _ in range(24):frame(g)
        actual=[read(g,0xC100+i) for i in range(7)]
        assert actual==[1,0x06,0xC6,0xC0,0,0x42,0x99],actual
        prefix=int.from_bytes(bytes(read(g,0xC110+i) for i in range(4)),'little')
        full=int.from_bytes(bytes(read(g,0xC114+i) for i in range(4)),'little')
        status=read(g,0xC118)
        assert prefix==zlib.crc32(data[:16]) and full==zlib.crc32(data),(model,name,hex(prefix),hex(full))
        assert status==(name=='match'),(model,name,status)
        assert bytes(read(g,0xC000+i) for i in range(256))==data
        assert not is_cgb(g) and read(g,0xFF40)&0x80
        cart={hex(a):n for a,n in writes.items() if a<0x8000 or 0xA000<=a<0xC000}
        serial={hex(a):n for a,n in writes.items() if a in (0xFF01,0xFF02)}
        snapshot={hex(a):n for a,n in writes.items() if 0xC000<=a<=0xC0FF}
        assert not cart and not serial and not snapshot,(cart,serial,snapshot)
        rgbbytes=bytes(v for p in pix for v in (p>>16&255,p>>8&255,p&255))
        pic=Image.frombytes('RGB',(160,144),rgbbytes);assert len(pic.getcolors(256) or [])>=2
        path=out/f'{model}-{name}.png';pic.save(path)
        trace=out/f'{model}-{name}-trace.json';trace.write_text(json.dumps({f'{a:04X}':n for a,n in sorted(writes.items())},indent=2)+'\n')
        receipt['results'].append(dict(model=model,fixture=name,entry_registers=actual,full_crc32=f'{full:08X}',prefix_crc32=f'{prefix:08X}',match=bool(status),writes_total=sum(writes.values()),cart_writes=0,serial_writes=0,snapshot_region_writes=0,png=path.name,png_sha256=sha(path.read_bytes()),trace_sha256=sha(trace.read_bytes())))
        print(model,name,'PASS',f'{prefix:08X}',f'{full:08X}',status,'writes',sum(writes.values()),'cart/serial/snapshot 0',flush=True)
        free(g);dealloc(g)
(out/'test_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
