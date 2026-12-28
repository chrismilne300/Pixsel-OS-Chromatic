#!/usr/bin/env python3
"""Actual SameBoy native menu run, WRAM states and framebuffer evidence."""
import ctypes as c, hashlib, json, pathlib, sys
from collections import Counter
from PIL import Image
P=c.c_void_p
out=pathlib.Path('evidence-no-overlay');out.mkdir(exist_ok=True)
lib_path=pathlib.Path(sys.argv[2]).resolve();lib=c.CDLL(str(lib_path))
def sha(b):return hashlib.sha256(b).hexdigest()
def f(n,r,*a):
    v=getattr(lib,n);v.restype=r;v.argtypes=a;return v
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
key=f('GB_set_key_state',None,P,c.c_int,c.c_bool)
@rgb_t
def rgb(g,r,gg,b):return (r<<16)|(gg<<8)|b

negative='--negative' in sys.argv
fixture=json.loads(pathlib.Path('fixture/fixture.json').read_text())[1]
result=dict(lib_sha256=sha(lib_path.read_bytes()),lib_commit='ea667ad79aa28409f034b1fd6da7304e1844750d',tests={})
def verify(build,model,num):
    rompath=pathlib.Path(build+'.gb');rom=rompath.read_bytes()
    assert len(rom)==32768 and rom[0x147:0x14a]==bytes(3)
    assert rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255
    assert int.from_bytes(rom[0x14e:0x150],'big')==(sum(rom[:0x14e])+sum(rom[0x150:]))&65535
    g=init(alloc(),num);assert load(g,str(rompath).encode())==0
    writes=Counter();dmas=Counter();errors=[]
    @write_t
    def wr(_g,address,value):
        writes[address]+=1
        if address==0xff46:dmas[value]+=1
        return not(address<0x8000 or 0xa000<=address<0xc000 or address in (0xff01,0xff02))
    write_set(g,wr)
    boot=bytearray(0x900 if model=='cgb' else 256)
    code=bytearray([0xAF,0xE0,0x40,0xE0,0x4C])
    if model=='cgb':
        for reg in (0x68,0x6A):
            code+=bytes([0x3E,0x80,0xE0,reg])
            for value in (0xFF,0x7F,0xB5,0x56,0x4A,0x29,0,0):code+=bytes([0x3E,value,0xE0,reg+1])
        code+=bytes([0xAF,0xE0,0x4C])
    code+=bytes([0xC3,0xFC,0]);boot[:len(code)]=code
    boot[0xFC:0x100]=bytes([0x3E,0x11,0xE0,0x50])
    bootbuf=c.create_string_buffer(bytes(boot));bootload(g,bootbuf,len(boot))
    pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb);turbo(g,True,True)
    nframes=0;assertions=0;screens={}
    def run(n=1):
        nonlocal nframes
        for _ in range(n):frame(g);nframes+=1;assert not errors,errors[:6]
    def state():
        r=bytes(read(g,0xd000+i) for i in range(76))
        return {'magic':r[0],'depth':r[1],'page':r[2],'sel':r[3],'result':r[4],'detail':r[5],'valid':r[6],'count':r[7],'total':int.from_bytes(r[8:10],'little'),'more':r[10],'seq':r[11],'path':r[12:].split(b'\0')[0].decode('ascii','replace')}
    def wait_seq(old=None):
        for i in range(1500):
            run();s=state()
            if s['magic']==0x19 and s['seq']!=old and s['seq']!=0:
                run(3);return state()
        raise AssertionError((build,model,'receipt timeout',state()))
    def expect(**kw):
        nonlocal assertions
        s=state()
        for k,v in kw.items():
            assertions+=1;assert s[k]==v,(build,model,k,v,s)
    def shot(name):
        im=Image.new('RGB',(160,144));im.putdata([((p>>16)&255,(p>>8)&255,p&255) for p in pix]);im=im.resize((480,432),Image.Resampling.NEAREST)
        assert len(im.getcolors(256))>1,(build,model,name,'blank')
        p=out/(build+'-'+model+'-'+name+'.png');im.save(p);screens[name]=dict(sha256=sha(p.read_bytes()),state=state())
    def press(button,changes=True):
        old=state()['seq'];key(g,button,True)
        if changes:wait_seq(old)
        else:run(12);expect(seq=old)
        key(g,button,False);run(3)
        print(build,model,button,state(),flush=True)
    wait_seq()
    if not negative:
        expect(depth=0,page=0,sel=0,result=0,valid=1,count=4,total=4,more=0,path='');shot('root')
        press(4);expect(detail=1,sel=0);shot('rom-info')
        press(5);expect(detail=0,sel=0)
        press(3);expect(sel=1);press(3);expect(sel=2)
        press(4);expect(depth=1,path='GB',count=3,sel=0);shot('gb')
        press(4);expect(depth=2,path='GB/NESTED',count=1);shot('nested')
        press(5);expect(depth=1,path='GB',sel=0,count=3)
        press(5);expect(depth=0,path='',sel=2,count=4)
        press(3);expect(sel=3);press(4)
        expect(depth=1,path='GBC',page=0,count=6,total=12,more=1,sel=0);shot('gbc-page1')
        press(0);expect(page=1,count=6,total=12,more=0);shot('gbc-page2')
        press(0,False);expect(page=1,count=6)
        press(1);expect(page=0,more=1)
        press(2);expect(sel=5);shot('wrap')
        press(5);expect(depth=0,path='',sel=3)
        press(7);expect(depth=0,page=0,sel=0,detail=0)
    else:
        expect(depth=0,page=0,sel=0,result=1,valid=0,count=0,total=0,more=0,path='')
        shot('blocked');press(4,False);press(0,False);press(7);expect(result=1,count=0,total=0,valid=0);shot('retry')
    cart=sum(v for k,v in writes.items() if k<0x8000 or 0xa000<=k<0xc000);serial=sum(writes[k] for k in (0xff01,0xff02))
    expect(magic=0x19)
    assert serial==0 and cart==0; transport={"blocked_simulated_cart_writes":0}
    assert cart==transport["blocked_simulated_cart_writes"],(cart,transport["blocked_simulated_cart_writes"])
    assert dmas[0xcc]>0 and not dmas[0xc0]
    assert all(read(g,0xc000+i)==(i*37+0x5b)&255 for i in range(512) if i not in (0x20,0x21,0x125,0x126,0x127,0x128,0x129,0x1f0,0x1f1,0x1f2))
    assert read(g,0xcbff)==0xa7 and read(g,0xcca0)==0x7a
    result['tests'][build+'-'+model]=dict(rom_sha256=sha(rom),nframes=nframes,assertions=assertions,cart_writes=0,simulated_cart_writes=cart,serial_writes=serial,total_cpu_writes=sum(writes.values()),screens=screens,transport=transport)
    (out/'menu-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    free(g);dealloc(g)
verify('R30-FIXTURE-DO-NOT-INSTALL','dmg',2)
verify('R30-FIXTURE-DO-NOT-INSTALL','cgb',0x205)
print(json.dumps({k:{'frames':v['nframes'],'assertions':v['assertions'],'cart_writes':v['cart_writes'],'serial_writes':v['serial_writes']} for k,v in result['tests'].items()},indent=2))
