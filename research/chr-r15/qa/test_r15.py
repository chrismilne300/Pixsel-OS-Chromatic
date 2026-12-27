#!/usr/bin/env python3
"""CHR-R15 native emulator QA, derived from R12/R14 A21 SameBoy harness.
No physical device paths or serial commands. Original minimal boot only, no retail boot ROM.
"""
import argparse
from collections import Counter
import ctypes as c
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ap=argparse.ArgumentParser()
ap.add_argument('lib',type=Path)
ap.add_argument('rom',type=Path)
ap.add_argument('--out',type=Path,default=Path(__file__).parent/'evidence')
args=ap.parse_args()
out=args.out
out.mkdir(parents=True,exist_ok=True)
P=c.c_void_p
lib=c.CDLL(str(args.lib.resolve()))
def f(name,restype,*types):
    v=getattr(lib,name);v.restype=restype;v.argtypes=types;return v
alloc=f('GB_alloc',P);init=f('GB_init',P,P,c.c_int);load=f('GB_load_rom',c.c_int,P,c.c_char_p)
bootload=f('GB_load_boot_rom_from_buffer',None,P,P,c.c_size_t)
frame=f('GB_run_frame',c.c_uint64,P);read=f('GB_read_memory',c.c_uint8,P,c.c_uint16)
key=f('GB_set_key_state',None,P,c.c_int,c.c_bool)
allow_illegal=f('GB_set_allow_illegal_inputs',None,P,c.c_bool)
bounce=f('GB_set_emulate_joypad_bouncing',None,P,c.c_bool)
keymask=f('GB_set_key_mask',None,P,c.c_int)
turbo=f('GB_set_turbo_mode',None,P,c.c_bool,c.c_bool)
rgb_t=c.CFUNCTYPE(c.c_uint32,P,c.c_uint8,c.c_uint8,c.c_uint8)
rgb_set=f('GB_set_rgb_encode_callback',None,P,rgb_t)
pixset=f('GB_set_pixels_output',None,P,P)
free=f('GB_free',None,P);dealloc=f('GB_dealloc',None,P)
write_t=c.CFUNCTYPE(c.c_bool,P,c.c_uint16,c.c_uint8)
write_set=f('GB_set_write_memory_callback',None,P,write_t)
is_cgb=f('GB_is_cgb_in_cgb_mode',c.c_bool,P)
@rgb_t
def rgb(g,r,gg,b):return (r<<16)|(gg<<8)|b
def sha(data):return hashlib.sha256(data).hexdigest()
rom=args.rom.read_bytes()
assert len(rom)==32768
assert rom[0x147:0x14A]==bytes(3),rom[0x147:0x14A].hex()
assert rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255
assert int.from_bytes(rom[0x14e:0x150], 'big')==(sum(rom[:0x14e])+sum(rom[0x150:]))&65535
assert rom[0x143]==0,hex(rom[0x143])
lib_sha=sha(args.lib.read_bytes())
assert lib_sha=='dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879',lib_sha
names=['Game Library','File Manager','Wireless Transfer','Photo Gallery','System Settings']
allresult=dict(rom=args.rom.name,rom_sha256=sha(rom),size=len(rom),header={
    'mapper':rom[0x147],'rom_size':rom[0x148],'ram_size':rom[0x149],'cgb_flag':rom[0x143],
    'header_checksum':'pass','global_checksum':'pass'},sameboy_upstream='LIJI32/SameBoy',
    sameboy_commit='ea667ad79aa28409f034b1fd6da7304e1844750d',sameboy_lib_sha256=lib_sha,
    boot='Original minimal bootstrap, no retail boot ROM; CGB grayscale initialized then DMG mode',
    bus_trace='SameBoy CPU memory-write callback uses return True (does not suppress writes); includes bootstrap',
    boundary='wrap',simultaneous_direction_test='SameBoy GB_set_allow_illegal_inputs enabled; chords atomic using key mask with contact bounce disabled; ordinary inputs use bounce',models={})
for model,num in [('dmg',2),('cgb',0x205)]:
    g=init(alloc(),num)
    assert load(g,str(args.rom.resolve()).encode())==0
    # Explicitly allow opposite directions for the simultaneous-input test.
    allow_illegal(g,True)
    writes=Counter()
    @write_t
    def record_write(_g,address,value):
        writes[address]+=1
        return True
    write_set(g,record_write)
    boot=bytearray(0x900 if model=='cgb' else 256)
    code=bytearray([0xAF,0xE0,0x40,0xE0,0x4C])
    if model=='cgb':
        # Original grayscale bootstrap palette; no copyrighted boot bytes.
        for reg in (0x68,0x6A):
            code+=bytes([0x3E,0x80,0xE0,reg])
            for value in (0xFF,0x7F,0xB5,0x56,0x4A,0x29,0,0):
                code+=bytes([0x3E,value,0xE0,reg+1])
        code+=bytes([0x3E,4,0xE0,0x4C])
    code+=bytes([0xC3,0xFC,0])
    assert len(code)<0xFC
    boot[:len(code)]=code
    boot[0xFC:0x100]=bytes([0x3E,1,0xE0,0x50])
    bootbuf=c.create_string_buffer(bytes(boot));bootload(g,bootbuf,len(boot))
    pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb);turbo(g,True,True)
    frames=0;events=[];captures={}
    def run(n):
        global frames
        for i in range(n):
            frame(g)
            frames+=1
    def state():return [read(g,0xC001),read(g,0xC002)]
    def expect(selection,page,label):
        a=state()
        assert a==[selection,page],(model,label,a,[selection,page])
        events.append(dict(label=label,selection=a[0],page=a[1],frame=frames))
    def shot(name):
        rgbbytes=bytes(v for p in pix for v in (p>>16&255,p>>8&255,p&255))
        im=Image.frombytes('RGB',(160,144),rgbbytes)
        assert len(im.getcolors(256) or [])>=2,(model,name,'blank')
        path=out/f'{model}-{name}.png';im.save(path)
        captures[name]=dict(native_rgb_sha256=sha(rgbbytes),png_sha256=sha(path.read_bytes()),colors=len(im.getcolors(256)),frame=frames)
        return captures[name]['native_rgb_sha256']
    def press(k,hold=3):
        key(g,k,True);run(hold);key(g,k,False);run(4)
    run(24)
    assert read(g,0xff40)&0x80 and read(g,0xff50)&1
    assert not is_cgb(g),(model,'mode')
    expect(0,0,'cold boot')
    home=shot('00-home')
    for k in [0,1,5,6,7]:
        press(k);expect(0,0,f'non-menu button {k} on home')
    key(g,3,True);run(30);expect(1,0,'held Down exactly one step')
    key(g,3,False);run(4);expect(1,0,'release Down')
    press(2);expect(0,0,'Up returns to first')
    press(2);expect(4,0,'Up wraps to last')
    press(3);expect(0,0,'Down wraps to first')
    # Simultaneous opposing directions cancel.
    bounce(g,False) # ideal simultaneous contacts rather than independent physical bounce
    keymask(g,(1<<2)|(1<<3));run(4);expect(0,0,'opposing directions cancel')
    keymask(g,0);run(4)
    # Menu A takes precedence over direction; detail B takes precedence over direction.
    keymask(g,(1<<4)|(1<<3));run(12);expect(0,1,'simultaneous A+Down opens current')
    keymask(g,0);run(4)
    keymask(g,(1<<5)|(1<<2));run(12);expect(0,0,'simultaneous B+Up goes back, no move')
    keymask(g,0);run(4)
    bounce(g,True)
    assert shot('chord-restored')==home,(model,'chord home restoration')
    page_hashes=[]
    for idx in range(5):
        expect(idx,0,f'{names[idx]} highlighted')
        main_hash=shot(f'{1+idx*2:02d}-highlight-{idx}')
        # Held A must open once, not cause secondary page action.
        key(g,4,True);run(20);expect(idx,1,f'{names[idx]} held A opened')
        key(g,4,False);run(4)
        expect(idx,1,f'{names[idx]} release A')
        detail=shot(f'{2+idx*2:02d}-page-{idx}')
        assert detail!=main_hash and detail!=home,(model,idx,'detail unchanged')
        page_hashes.append(detail)
        for k in [0,1,2,3,4,6,7]:
            press(k);expect(idx,1,f'{names[idx]} detail inert button {k}')
        assert shot(f'page-{idx}-verified')==detail,(model,idx,'unexpected page pixel change')
        key(g,5,True);run(20);expect(idx,0,f'{names[idx]} held B returns')
        key(g,5,False);run(4);expect(idx,0,f'{names[idx]} B release')
        assert shot(f'back-{idx}')==main_hash,(model,idx,'menu restoration pixel mismatch')
        if idx<4:press(3)
    assert len(set(page_hashes))==5,(model,'duplicate detail pages')
    press(3);expect(0,0,'Down wraps first')
    assert shot('restored')==home,(model,'home restored pixel mismatch')
    run(60);expect(0,0,'idle stabilized')
    cart={f'{a:04X}':n for a,n in writes.items() if a<0x8000 or 0xA000<=a<0xC000}
    serial={f'{a:04X}':n for a,n in writes.items() if a in (0xFF01,0xFF02)}
    assert not cart and not serial,(model,cart,serial)
    trace=dict(total_writes=sum(writes.values()),unique_addresses=len(writes),cart_write_count=sum(cart.values()),serial_write_count=sum(serial.values()),writes_by_address={f'{a:04X}':n for a,n in sorted(writes.items())})
    trace_path=out/f'{model}-bus-trace.json';trace_path.write_text(json.dumps(trace,indent=2)+'\n')
    allresult['models'][model]=dict(mode='DMG compatibility' if model=='cgb' else 'DMG',frames=frames,events=events,home_restored=True,all_five_distinct_pages=True,cart_write_count=0,serial_write_count=0,total_cpu_writes=trace['total_writes'],unique_written_addresses=trace['unique_addresses'],captures=captures,bus_trace_sha256=sha(trace_path.read_bytes()),bootstrap_sha256=sha(boot))
    print(model,'PASS',len(events),'assertions,',frames,'frames,',trace['total_writes'],'CPU writes, 0 cart/serial',flush=True)
    free(g);dealloc(g)
(out/'sameboy-receipt.json').write_text(json.dumps(allresult,indent=2)+'\n')
# Actual emulator frame atlas: nearest-neighbor 3x only; labels are outside frames.
for model in ['dmg','cgb']:
    labels=[('00-home','Home')]+[(f'{2+i*2:02d}-page-{i}',n) for i,n in enumerate(names)]
    scale=3; w=160*scale; h=144*scale; margin=18; gap=18; title_h=28; label_h=26
    atlas=Image.new('RGB',(3*w+4*margin,2*(h+label_h)+gap+title_h+3*margin),(25,29,35))
    d=ImageDraw.Draw(atlas);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
    d.text((margin,margin),'PIXSEL OS CHR-R15 - actual SameBoy '+model.upper()+' captures (3x)',font=font,fill=(238,242,235))
    for i,(n,label) in enumerate(labels):
        x=margin+(i%3)*(w+margin); y=margin+title_h+(i//3)*(h+label_h+gap)
        d.text((x,y),label,font=font,fill=(238,242,235))
        atlas.paste(Image.open(out/f'{model}-{n}.png').resize((w,h),Image.Resampling.NEAREST),(x,y+label_h))
    atlas.save(out/f'CHR-R15_{model.upper()}_SameBoy_Atlas.png')
print('PASS entire suite')
