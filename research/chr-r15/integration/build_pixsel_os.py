#!/usr/bin/env python3
"""CHR-R15A: ordinary GB menu test. A21 boot/input/copy; original Pocket Milo tiles.
No cart, save, serial, or transport operations; volatile UI only.
"""
import argparse, hashlib, json
from pathlib import Path
from a21_build_fixture import ASM,MARKER
HERE=Path(__file__).resolve().parent
MENU=('Game Library','File Manager','Wireless Transfer','Photo Gallery','System Settings')
DETAIL=(('No SD reader','Not scanned','Driver pending'),
        ('No SD access','No file commands','Read only pending'),
        ('Radio not tested','Receiver pending','No transfer sent'),
        ('No photos loaded','Gallery UI test','Camera pending'),
        ('ROM only UI test','32 KB mapper 0','No save access'))
ROWS=(4,6,8,10,12)
def sha(b):return hashlib.sha256(b).hexdigest()
NATIVE_SHA='4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c'
def graphics(raw,glyphs):
    # All 96 original tiles A0..FF -> unsigned 0..95, and complemented
    # for dark-on-white. Second unchanged copy for highlight.
    assert len(raw)==1536 and sha(raw)==NATIVE_SHA
    glyphs={k:v['index']-0xa0 for k,v in glyphs.items()}
    assert glyphs[' ']==0
    tiles=bytes(v^255 for v in raw)+raw
    def text(s,inv=False):
        assert len(s)<=18,(s,len(s))
        return bytes(glyphs[c]+(96 if inv else 0) for c in s.ljust(18))
    def row(s,inv=False,cursor=False):
        if cursor:
            assert len(s)<=17
            inside=bytes([0x50+(96 if inv else 0)])+text(s,inv)[:17]
        else:inside=text(s,inv)
        return bytes([0x54])+inside+bytes([0x55])
    def page(title,content,footer):
        m=bytearray(576)
        m[:20]=bytes([0x51]+[0x52]*18+[0x53])
        m[17*32:17*32+20]=bytes([0x56]+[0x57]*18+[0x58])
        for y in range(1,17):m[y*32:y*32+20]=row('')
        def put(y,s,inv=False,center=False):
            if center:s=s.center(18)
            m[y*32:y*32+20]=row(s,inv)
        put(1,'PIXSEL OS  R15A',True,True)
        put(2,title,False,True)
        for y,s in content.items():put(y,s)
        for y,s in footer.items():put(y,s,True,True)
        return m
    root=page('CHROMATIC EDITION',{}, {14:'UI TEST ONLY',15:'UD Select  A Open',16:'No SD access'})
    for y,name in zip(ROWS,MENU):root[y*32:y*32+20]=row(' '+name)
    details=[page(title,{4:lines[0].center(18),6:lines[1].center(18),8:lines[2].center(18),12:'Functions pending'.center(18)}, {15:'B Back',16:'UI TEST ONLY'}) for title,lines in zip(MENU,DETAIL)]
    rows={}
    for i,name in enumerate(MENU):
        rows['norm'+str(i)]=row(' '+name)
        rows['sel'+str(i)]=row(name,True,True)
    return tiles,root,details,rows
def build(raw,glyphs):
    a=ASM(0x150)
    tiles,root,details,rowdata=graphics(raw,glyphs)
    a.b(0xF3);a.ld16(0x31,0xDFF0)
    a.b(0xAF,0xEA,0xFF,0xFF,0xE0,0x0F)
    a.b(0xF0,0x40,0xCB,0x7F);a.jr(0x28,'lcd_off')
    a.lab('wait_initial_vblank');a.b(0xF0,0x44,0xFE,144);a.jr(0x38,'wait_initial_vblank')
    a.lab('lcd_off');a.ldh(0x40,0)
    a.abs(0x11,'tiles');a.ld16(0x21,0x8000);a.ld16(0x01,len(tiles));a.call('copy')
    a.ld16(0x21,0x9800);a.ld16(0x01,1024)
    a.lab('clear_map');a.b(0xAF,0x22,0x0B,0x78,0xB1);a.jr(0x20,'clear_map')
    for port,v in ((0x42,0),(0x43,0),(0x47,0xE4),(0x26,0)):a.ldh(port,v)
    a.b(0xAF,0xEA,0,0xC0,0xEA,1,0xC0,0xEA,2,0xC0)
    a.call('paint_main');a.ldh(0x40,0x91)
    a.lab('loop');a.lab('wait_active');a.b(0xF0,0x44,0xFE,144);a.jr(0x30,'wait_active')
    a.lab('wait_vblank');a.b(0xF0,0x44,0xFE,144);a.jr(0x38,'wait_vblank')
    a.ldh(0,0x20)
    for _ in range(6):a.b(0xF0,0)
    a.b(0x2F,0xE6,15,0x47)
    a.ldh(0,0x10)
    for _ in range(6):a.b(0xF0,0)
    a.b(0x2F,0xE6,15,0x4F);a.ldh(0,0x30)
    a.b(0x79,0xCB,0x37,0xB0,0x5F,0xFA,0,0xC0,0x2F,0xA3,0x57,0x7B,0xEA,0,0xC0)
    a.b(0xFA,2,0xC0,0xA7);a.jr(0x28,'main_input')
    a.b(0xCB,0x6A);a.abs(0xCA,'loop')
    # B detail: preserve current selection and redraw main.
    a.b(0xAF,0xEA,2,0xC0);a.ldh(0x40,0);a.call('paint_main');a.ldh(0x40,0x91);a.abs(0xC3,'loop')
    a.lab('main_input')
    a.b(0xCB,0x62);a.jr(0x28,'directions')
    # A menu: display passive detail, no hardware feature invoked.
    a.b(0x3E,1,0xEA,2,0xC0);a.ldh(0x40,0);a.call('paint_detail');a.ldh(0x40,0x91);a.abs(0xC3,'loop')
    a.lab('directions');a.b(0x7A,0xE6,0x0C,0xFE,4);a.jr(0x28,'up');a.b(0xFE,8);a.jr(0x28,'down');a.abs(0xC3,'loop')
    a.lab('up');a.b(0xFA,1,0xC0,0xA7);a.jr(0x20,'dec');a.b(0x3E,5)
    a.lab('dec');a.b(0x3D);a.jr(0x18,'new_sel')
    a.lab('down');a.b(0xFA,1,0xC0,0x3C,0xFE,5);a.jr(0x38,'new_sel');a.b(0xAF)
    a.lab('new_sel')
    # Copy just two 20-byte rows in VBlank.
    a.b(0xF5,0xFA,1,0xC0);a.call('normal_row');a.b(0xF1,0xEA,1,0xC0);a.call('selected_row');a.abs(0xC3,'loop')
    a.lab('normal_row');a.abs(0x21,'normal_table');a.jr(0x18,'row_lookup')
    a.lab('selected_row');a.abs(0x21,'selected_table')
    a.lab('row_lookup');a.b(0x87,0x87,0x5F,0x16,0,0x19,0x2A,0x5F,0x2A,0x57,0x2A,0x66,0x6F);a.ld16(0x01,20);a.abs(0xC3,'copy')
    a.lab('paint_main');a.abs(0x11,'main_map');a.ld16(0x21,0x9800);a.ld16(0x01,len(root));a.call('copy');a.b(0xFA,1,0xC0);a.abs(0xC3,'selected_row')
    a.lab('paint_detail');a.b(0xFA,1,0xC0,0x87,0x5F,0x16,0);a.abs(0x21,'detail_table');a.b(0x19,0x2A,0x5F,0x7E,0x57);a.ld16(0x21,0x9800);a.ld16(0x01,len(root));a.abs(0xC3,'copy')
    a.lab('copy');a.b(0x1A,0x22,0x13,0x0B,0x78,0xB1);a.jr(0x20,'copy');a.b(0xC9)
    a.lab('code_end')
    a.lab('normal_table')
    for i,y in enumerate(ROWS):a.fix.append((len(a.code),'norm'+str(i),False));a.w(0);a.w(0x9800+32*y)
    a.lab('selected_table')
    for i,y in enumerate(ROWS):a.fix.append((len(a.code),'sel'+str(i),False));a.w(0);a.w(0x9800+32*y)
    a.lab('detail_table')
    for i in range(5):a.fix.append((len(a.code),'detail'+str(i),False));a.w(0)
    for label,data in rowdata.items():a.lab(label);a.b(*data)
    a.lab('tiles');a.b(*tiles);a.lab('main_map');a.b(*root)
    for i,detail in enumerate(details):a.lab('detail'+str(i));a.b(*detail)
    a.lab('payload_end');rom=bytearray(32768)
    rom[0x100:0x104]=bytes([0,0xC3,0x50,1]);assert len(MARKER)==48;rom[0x104:0x134]=MARKER
    rom[0x134:0x13D]=b'PIXSEL OS';rom[0x143]=0;rom[0x144:0x146]=b'00';rom[0x146:0x14D]=bytes([0,0,0,0,1,0x33,0])
    code=a.finalize();assert 0x150+len(code)<0x8000;rom[0x150:0x150+len(code)]=code
    rom[0x14D]=(-sum(rom[0x134:0x14D])-25)&255
    csum=(sum(rom)-rom[0x14E]-rom[0x14F])&65535;rom[0x14E:0x150]=csum.to_bytes(2,'big')
    assert len(rom)==32768 and rom[0x147:0x14A]==bytes(3)
    assert rom[0x14D]==(-sum(rom[0x134:0x14D])-25)&255 and csum==(sum(rom)-sum(rom[0x14E:0x150]))&65535
    return bytes(rom),a.labels
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=HERE/'Pixsel_OS_Chromatic_R15.gb');args=p.parse_args()
    raw=bytes.fromhex((HERE/'milo_tiles_A0_FF.hex').read_text());font=json.loads((HERE/'milo_font_native.json').read_text());rom,sym=build(raw,font);args.out.write_bytes(rom)
    receipt={'rom':args.out.name,'bytes':len(rom),'sha256':sha(rom),'header_type':rom[0x147],'header_ram_size':rom[0x149],'header_cgb':rom[0x143],'native_tiles_sha256':sha(raw),'native_tiles':96,'tiles_total':192,'symbols':{k:f'{v:04X}' for k,v in sym.items()},'ram':{'0xC000':'previous buttons','0xC001':'selection 0..4','0xC002':'page 0 menu 1 detail'},'storage':'none','serial':'none'}
    (args.out.parent/'build_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
