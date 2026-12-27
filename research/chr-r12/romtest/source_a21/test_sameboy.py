#!/usr/bin/env python3
"""Original minimal bootstrap + real SameBoy CPU/PPU/APU, not retail/FPGA boot."""
import sys, ctypes as c, pathlib, struct, json, hashlib
from PIL import Image
lib=c.CDLL(sys.argv[1]); P=c.c_void_p
def f(name,restype,*types):
    v=getattr(lib,name);v.restype=restype;v.argtypes=types;return v
alloc=f('GB_alloc',P);init=f('GB_init',P,P,c.c_int);load=f('GB_load_rom',c.c_int,P,c.c_char_p)
bootload=f('GB_load_boot_rom_from_buffer',None,P,P,c.c_size_t)
frame=f('GB_run_frame',c.c_uint64,P);read=f('GB_read_memory',c.c_uint8,P,c.c_uint16)
key=f('GB_set_key_state',None,P,c.c_int,c.c_bool)
f('GB_set_turbo_mode',None,P,c.c_bool,c.c_bool)
rgb_t=c.CFUNCTYPE(c.c_uint32,P,c.c_uint8,c.c_uint8,c.c_uint8)
sample_t=c.CFUNCTYPE(None,P,c.POINTER(c.c_int16))
rgb_set=f('GB_set_rgb_encode_callback',None,P,rgb_t)
pixset=f('GB_set_pixels_output',None,P,P);samp_set=f('GB_apu_set_sample_callback',None,P,sample_t)
rate=f('GB_set_sample_rate',None,P,c.c_uint)
free=f('GB_free',None,P);dealloc=f('GB_dealloc',None,P)
is_cgb=f('GB_is_cgb_in_cgb_mode',c.c_bool,P)
D=pathlib.Path(__file__).parent
out=D/'evidence';out.mkdir(exist_ok=True)
@rgb_t
def rgb(g,r,gg,b):return (r<<16)|(gg<<8)|b
allresult={}
for model,ext,num in [('dmg','gb',2),('cgb','gbc',0x205)]:
    g=init(alloc(),num);rom=D/'roms'/f'Pixsel_Preference_Test.{ext}'
    assert load(g,str(rom).encode())==0
    boot=bytearray(0x900 if ext=='gbc' else 256)
    boot[:8]=bytes([0xAF,0xE0,0x40,0xE0,0x4C,0xC3,0xFC,0])
    boot[0xFC:0x100]=bytes([0x3E,1,0xE0,0x50])
    bootbuf=c.create_string_buffer(bytes(boot));bootload(g,bootbuf,len(boot))
    pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
    samples=[]; rows=[]
    @sample_t
    def sample(g,s):samples.append((s[0],s[1]))
    rate(g,48000);samp_set(g,sample);lib.GB_set_turbo_mode(g,True,True)
    def lum(x,y):
        p=pix[y*160+x];return (p>>16&255)+(p>>8&255)+(p&255)
    def snap(name):
        rgbbytes=bytes(v for p in pix for v in (p>>16&255,p>>8&255,p&255))
        Image.frombytes('RGB',(160,144),rgbbytes).save(out/f'{model}-{name}.png')
    def run():
        start=len(samples); ns=frame(g);tone=read(g,0xff26)&1
        row=dict(frame=len(rows),ns=ns,first_sample=start,samples=len(samples)-start,marker=lum(80,64),nr52_ch1=tone,peak=max((abs(v) for s in samples[start:] for v in s),default=0),countdown=read(g,0xc001))
        rows.append(row);return row
    for i in range(15):run()
    assert read(g,0xff40)==0x91 and read(g,0xff50)&1 and read(g,0xc001)==0
    if ext=='gbc':assert is_cgb(g)
    idle=lum(80,64);assert idle<180,idle;snap('idle')
    def ind(i):return lum((3+(i%4)*4)*8+4,(14 if i<4 else 16)*8+4)
    base=[ind(i) for i in range(8)]
    key(g,4,True); pulse=[]
    for i in range(24):
        r=run();pulse.append(r)
        if r['marker']>idle+300 and not any(q['marker']>idle+300 for q in pulse[:-1]):snap('active')
    flashes=[i for i,r in enumerate(pulse) if r['marker']>idle+300];tones=[i for i,r in enumerate(pulse) if r['nr52_ch1']]
    print(model,'hold flash',flashes,'tone',tones,flush=True)
    assert len(flashes)==8 and 7<=len(tones)<=8 and abs(flashes[0]-tones[0])<=1
    assert lum(80,64)==idle and not read(g,0xc001) and ind(4)<base[4]-100
    key(g,4,False)
    for i in range(4):run()
    assert ind(4)==base[4]
    key(g,4,True);second=[run(),run()];key(g,4,False);second.extend(run() for i in range(12))
    flashes2=[i for i,r in enumerate(second) if r['marker']>idle+300];tones2=[i for i,r in enumerate(second) if r['nr52_ch1']]
    assert len(flashes2)==8 and 7<=len(tones2)<=8
    for i in range(8):
        if i==4:continue
        key(g,i,True);run();run()
        for j in range(8):
            if i==j:assert ind(j)<base[j]-100,(model,i,j,ind(j),base[j])
            else: assert ind(j)==base[j],(model,i,j,ind(j),base[j])
        key(g,i,False);run();run()
    snap('restored')
    # Frequency estimate from interior of first pulse: sign changes across
    # full 512Hz cycle; discard onset/tail and DC settling.
    s0=pulse[tones[0]]['first_sample']+2400;s1=s0+2400
    crossings=[i for i in range(s0+1,s1) if samples[i-1][0]<0<=samples[i][0]]
    hz=(len(crossings)-1)*48000/(crossings[-1]-crossings[0]);assert 505<=hz<=519,(model,hz)
    data=b''.join(struct.pack('<hh',*s) for s in samples)
    (out/f'{model}.pcm').write_bytes(data)
    (out/f'{model}-frames.json').write_text(json.dumps(rows,indent=2)+'\n')
    allresult[model]=dict(rom_sha256=hashlib.sha256(rom.read_bytes()).hexdigest(),all_eight_indicators=True,hold_flash_frames=flashes,hold_tone_frames=tones,second_flash_frames=flashes2,second_tone_frames=tones2,marker_idle_luma_sum=idle,marker_active_luma_sum=pulse[flashes[0]]['marker'],estimated_hz=hz,sample_count=len(samples),sample_rate=48000,peak_pcm=max(abs(v) for s in samples for v in s))
    print(model,'PASS',allresult[model],flush=True)
    free(g);dealloc(g)
(out/'sameboy-receipt.json').write_text(json.dumps(allresult,indent=2)+'\n')
