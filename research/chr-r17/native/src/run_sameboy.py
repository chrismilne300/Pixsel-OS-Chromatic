#!/usr/bin/env python3
"""Actual SameBoy execution, no external ROM, no device interface."""
import ctypes as c,hashlib,json,pathlib,sys
from collections import Counter
P=c.c_void_p
lib_path=pathlib.Path(sys.argv[1]).resolve()
rom_path=pathlib.Path(sys.argv[2]).resolve()
out=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else pathlib.Path('sameboy-receipt.json')
lib=c.CDLL(str(lib_path))
def sha(b):return hashlib.sha256(b).hexdigest()
def f(name,restype,*types):
    v=getattr(lib,name);v.restype=restype;v.argtypes=types;return v
alloc=f('GB_alloc',P);init=f('GB_init',P,P,c.c_int)
load=f('GB_load_rom',c.c_int,P,c.c_char_p)
bootload=f('GB_load_boot_rom_from_buffer',None,P,P,c.c_size_t)
frame=f('GB_run_frame',c.c_uint64,P)
read=f('GB_read_memory',c.c_uint8,P,c.c_uint16)
turbo=f('GB_set_turbo_mode',None,P,c.c_bool,c.c_bool)
rgb_t=c.CFUNCTYPE(c.c_uint32,P,c.c_uint8,c.c_uint8,c.c_uint8)
rgb_set=f('GB_set_rgb_encode_callback',None,P,rgb_t)
pixset=f('GB_set_pixels_output',None,P,P)
free=f('GB_free',None,P);dealloc=f('GB_dealloc',None,P)
write_t=c.CFUNCTYPE(c.c_bool,P,c.c_uint16,c.c_uint8)
write_set=f('GB_set_write_memory_callback',None,P,write_t)
@rgb_t
def rgb(g,r,gg,b):return (r<<16)|(gg<<8)|b
rom=rom_path.read_bytes()
assert len(rom)==32768 and rom[0x147:0x14a]==bytes(3)
assert rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255
assert int.from_bytes(rom[0x14e:0x150],'big')==(sum(rom[:0x14e])+sum(rom[0x150:]))&65535
assert rom[0x143]==0
libsha=sha(lib_path.read_bytes())
assert libsha=='dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879'
result=dict(rom=rom_path.name,rom_sha256=sha(rom),rom_size=len(rom),header_check='PASS',mapper=0,sram=0,libsha=libsha,lib_commit='ea667ad79aa28409f034b1fd6da7304e1844750d',models={})
for model,num in [('dmg',2),('cgb',0x205)]:
    g=init(alloc(),num)
    assert load(g,str(rom_path).encode())==0
    writes=Counter()
    @write_t
    def record_write(_g,address,value):
        writes[address]+=1
        return True
    write_set(g,record_write)
    # Exact R15 original minimal bootstrap, not retail boot ROM.
    boot=bytearray(0x900 if model=='cgb' else 256)
    code=bytearray([0xAF,0xE0,0x40,0xE0,0x4C])
    if model=='cgb':
        for reg in (0x68,0x6A):
            code+=bytes([0x3E,0x80,0xE0,reg])
            for value in (0xFF,0x7F,0xB5,0x56,0x4A,0x29,0,0):code+=bytes([0x3E,value,0xE0,reg+1])
        code+=bytes([0x3E,4,0xE0,0x4C])
    code+=bytes([0xC3,0xFC,0])
    boot[:len(code)]=code
    boot[0xFC:0x100]=bytes([0x3E,1,0xE0,0x50])
    bootbuf=c.create_string_buffer(bytes(boot));bootload(g,bootbuf,len(boot))
    pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb);turbo(g,True,True)
    for n in range(1,1601):
        frame(g)
        r=bytes(read(g,0xd000+i) for i in range(17))
        if r[:4]==b'R17F':break
    else: raise AssertionError((model,'receipt timeout',r.hex()))
    def u16(i):return int.from_bytes(r[i:i+2],'little')
    cart=sum(v for k,v in writes.items() if k<0x8000 or 0xa000<=k<0xc000)
    serial=sum(writes[k] for k in (0xff01,0xff02))
    stack_addresses=[k for k in writes if 0xd014<=k<0xe000]
    assert stack_addresses and min(stack_addresses)>0xd013,(model,'stack collided')
    model_result=dict(observed_high_wram_min=hex(min(stack_addresses)),observed_high_wram_max=hex(max(stack_addresses)),observed_high_wram_unique=len(stack_addresses),frames=n,receipt=r.hex(),assertions=u16(4),failure_line=u16(6),max_provider_calls=u16(8),page_bytes=r[10],fatfs_bytes=r[11],dir_bytes=r[12],filinfo_bytes=r[13],cycle_reads=u16(14),cart_writes=cart,serial_writes=serial,total_cpu_writes=sum(writes.values()),unique_addresses=len(writes),bootstrap_sha256=sha(boot))
    print(model,model_result,flush=True)
    result['models'][model]=model_result
    out.write_text(json.dumps(result,indent=2)+'\n')
    assert r[16]==0xa5 and u16(4)==56 and u16(6)==0 and u16(8)==512
    assert cart==serial==0,(model,cart,serial)
    free(g);dealloc(g)
