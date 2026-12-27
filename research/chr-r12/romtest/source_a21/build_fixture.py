#!/usr/bin/env python3
"""Build two original, ROM-only Game Boy hardware-test cartridges.

No assembler, external graphics/music/code or original boot ROM needed.
The 48 bytes at 0104 are the standard cartridge-header compatibility marker,
not game artwork; required by native GB boot checks. No sample data or songs.
"""
from pathlib import Path
import argparse, hashlib

# Original 5x7 tile font limited to fixture labels.
FONT = {
'A': ["01110","10001","10001","11111","10001","10001","10001"],
'B': ["11110","10001","10001","11110","10001","10001","11110"],
'C': ["01111","10000","10000","10000","10000","10000","01111"],
'D': ["11110","10001","10001","10001","10001","10001","11110"],
'E': ["11111","10000","10000","11110","10000","10000","11111"],
'F': ["11111","10000","10000","11110","10000","10000","10000"],
'G': ["01111","10000","10000","10011","10001","10001","01111"],
'H': ["10001","10001","10001","11111","10001","10001","10001"],
'I': ["11111","00100","00100","00100","00100","00100","11111"],
'L': ["10000","10000","10000","10000","10000","10000","11111"],
'O': ["01110","10001","10001","10001","10001","10001","01110"],
'P': ["11110","10001","10001","11110","10000","10000","10000"],
'R': ["11110","10001","10001","11110","10100","10010","10001"],
'S': ["01111","10000","10000","01110","00001","00001","11110"],
'T': ["11111","00100","00100","00100","00100","00100","00100"],
'U': ["10001","10001","10001","10001","10001","10001","01110"],
'X': ["10001","10001","01010","00100","01010","10001","10001"],
}
MARKER=bytes.fromhex("CEED6666CC0D000B03730083000C000D0008111F8889000EDCCC6EE6DDDDD999BBBB67636E0EECCCDDDC999FBBB9333E")
# Tiny linker: explicit SM83 opcodes, labels resolved/checked.
class ASM:
    def __init__(self, base): self.base=base; self.code=bytearray(); self.labels={}; self.fix=[]
    @property
    def pc(self):return self.base+len(self.code)
    def b(self,*v):self.code.extend(v)
    def w(self,v):self.b(v&255,v>>8)
    def lab(self,s):assert s not in self.labels;self.labels[s]=self.pc
    def abs(self,op,l):self.b(op);self.fix.append((len(self.code),l,False));self.w(0)
    def jr(self,op,l):self.b(op);self.fix.append((len(self.code),l,True));self.b(0)
    def ld16(self,op,v):self.b(op);self.w(v)
    def ldh(self, a, v):self.b(0x3E,v,0xE0,a)
    def call(self,l):self.abs(0xCD,l)
    def finalize(self):
        for i,l,rel in self.fix:
            x=self.labels[l]
            if rel:
                n=x-(self.base+i+1);assert -128<=n<=127,(l,n);self.code[i]=n&255
            else:self.code[i:i+2]=x.to_bytes(2,'little')
        return self.code

def build(color):
    a=ASM(0x150)
    a.b(0xF3);a.ld16(0x31,0xDFF0) # DI, SP
    a.b(0xAF,0xEA,0xFF,0xFF,0xE0,0x0F) # IE/IF disabled
    # Wait for safe PPU stop if LCD is active.
    a.b(0xF0,0x40,0xCB,0x7F);a.jr(0x28,'lcd_off')
    a.lab('wait_initial_vblank');a.b(0xF0,0x44,0xFE,144);a.jr(0x38,'wait_initial_vblank')
    a.lab('lcd_off');a.ldh(0x40,0)
    # CGB both VRAM banks map attributes known zero, normal speed.
    if color:
        a.ldh(0x4F,1);a.ld16(0x21,0x9800);a.ld16(0x01,1024)
        a.lab('clear_attr');a.b(0xAF,0x22,0x0B,0x78,0xB1);a.jr(0x20,'clear_attr')
        a.ldh(0x4F,0)
    # tile graphics -> $8000; map -> $9800
    a.abs(0x11,'tiles');a.ld16(0x21,0x8000);a.ld16(0x01,16*(4+len(FONT)));a.call('copy')
    a.abs(0x11,'map');a.ld16(0x21,0x9800);a.ld16(0x01,1024);a.call('copy')
    a.ldh(0x42,0);a.ldh(0x43,0)
    a.ldh(0x47,0xF4)
    if color:
        a.ldh(0x68,0x80)
        for v in (0xFF,0x7F,0x10,0x42,0,0,0,0):a.ldh(0x69,v)
    a.b(0xAF,0xEA,0,0xC0,0xEA,1,0xC0) # previous buttons, countdown
    # Silent until edge-triggered test. Disable then enable audio.
    a.ldh(0x26,0);a.ldh(0x26,0x80);a.ldh(0x24,0x77);a.ldh(0x25,0x11)
    a.ldh(0x10,0);a.ldh(0x12,0)
    a.ldh(0x40,0x91)
    # stable frame poll: after active scan, one poll in VBlank
    a.lab('loop');a.lab('wait_active');a.b(0xF0,0x44,0xFE,144);a.jr(0x30,'wait_active')
    a.lab('wait_vblank');a.b(0xF0,0x44,0xFE,144);a.jr(0x38,'wait_vblank')
    # Existing flash timeout before checking a new edge.
    a.b(0xFA,1,0xC0,0xA7);a.jr(0x28,'poll');a.b(0x3D,0xEA,1,0xC0);a.jr(0x20,'poll')
    a.call('flash_off')
    a.lab('poll')
    # Directions and button nibbles input settles via 6 reads.
    a.ldh(0,0x20)
    for _ in range(6):a.b(0xF0,0)
    a.b(0x2F,0xE6,15,0x47) # B active-high directions
    a.ldh(0,0x10)
    for _ in range(6):a.b(0xF0,0)
    a.b(0x2F,0xE6,15,0x4F) # C active-high buttons
    a.ldh(0,0x30)
    # Brightness marker + short APU tone only on A rising edge and prior pulse complete.
    a.b(0x79,0xE6,1);a.jr(0x28,'previous');a.b(0xFA,0,0xC0,0xE6,1);a.jr(0x20,'previous')
    a.b(0xFA,1,0xC0,0xA7);a.jr(0x20,'previous')
    a.call('flash_on')
    a.b(0x3E,8,0xEA,1,0xC0)
    a.ldh(0x11,0xA0) # 50% duty, length = 32 steps = 125ms nominal
    a.ldh(0x12,0xF0) # constant max initial amplitude
    a.ldh(0x13,0)    # 512Hz: 131072/(2048-$700)
    a.ldh(0x14,0xC7) # length enabled, trigger
    a.lab('previous');a.b(0x79,0xEA,0,0xC0)
    # each key is independently visible, row 14/16
    for reg,row in [(0x78,14),(0x79,16)]:
        for bit,x in enumerate((3,7,11,15)):
            a.b(reg,0xE6,1<<bit);a.jr(0x28,f'idle_{row}_{bit}')
            a.b(0x3E,1);a.jr(0x18,f'put_{row}_{bit}')
            a.lab(f'idle_{row}_{bit}');a.b(0x3E,3)
            a.lab(f'put_{row}_{bit}');a.b(0xEA);a.w(0x9800+32*row+x)
    a.abs(0xC3,'loop')
    # palette change marker: white active, black idle. Text+border unaffected.
    for label,value in [('flash_on',1),('flash_off',0)]:
        a.lab(label)
        a.ldh(0x47,0xC4 if value else 0xF4)
        if color:
            a.ldh(0x68,0x84);a.ldh(0x69,0xFF if value else 0);a.ldh(0x69,0x7F if value else 0)
        a.b(0xC9)
    a.lab('copy');a.b(0x1A,0x22,0x13,0x0B,0x78,0xB1);a.jr(0x20,'copy');a.b(0xC9)
    a.lab('tiles')
    a.b(*([0,0]*8));a.b(*([255,255]*8));a.b(*([0,255]*8));a.b(*([255,0]*8))
    ids={c:i+4 for i,c in enumerate(FONT)}
    for rows in FONT.values():
        for row in rows+['00000']:
            px=int(row,2)<<2;a.b(px,px)
    m=bytearray(1024)
    def txt(x,y,s):
        for i,c in enumerate(s):
            m[y*32+x+i]=ids[c] if c!=' ' else 0
    txt(2,1,'PIXSEL PREF TEST');txt(2,2,'A PULSE  GB'+('C' if color else ''))
    for y in range(4,13):
        for x in range(3,17):m[y*32+x]=1 if y in (4,12) or x in (3,16) else 2
    for y,labels in ((14,'RLUD'),(16,'ABST')):
        for x,c in zip((2,6,10,14),labels):txt(x,y,c);m[y*32+x+1]=3
    a.lab('map');a.b(*m)
    rom=bytearray(32768);rom[0x100:0x104]=bytes([0,0xC3,0x50,1])
    assert len(MARKER)==48
    rom[0x104:0x134]=MARKER
    title=('PIXSELPREFC' if color else 'PIXSELPREFG').encode('ascii')
    rom[0x134:0x134+len(title)]=title
    rom[0x143]=0x80 if color else 0
    rom[0x144:0x146]=b'00' # no licensed publisher code
    rom[0x146:0x14D]=bytes([0,0,0,0,1,0x33,0]) # no SGB, ROM-only, 32K, no RAM, non-Japan
    code=a.finalize();rom[0x150:0x150+len(code)]=code
    rom[0x14D]=(-sum(rom[0x134:0x14D])-25)&255
    csum=(sum(rom)-rom[0x14E]-rom[0x14F])&65535
    rom[0x14E:0x150]=csum.to_bytes(2,'big')
    assert len(rom)==32768 and (-sum(rom[0x134:0x14D])-25)&255==rom[0x14D]
    assert (sum(rom)-rom[0x14E]-rom[0x14F])&65535==csum
    return bytes(rom),a.labels

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=Path(__file__).parent/'roms');args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    for color,ext in ((False,'gb'),(True,'gbc')):
        data,labels=build(color);path=args.out/f'Pixsel_Preference_Test.{ext}';path.write_bytes(data)
        print(f'{path.name} {len(data)} bytes SHA256 {hashlib.sha256(data).hexdigest()}')
        print('symbols:', ', '.join(f'{k}={v:04X}' for k,v in labels.items()))
if __name__=='__main__':main()
