#!/usr/bin/env python3
"""Original small ROM-only SMS and NES diagnostic builders.
No proprietary graphics, audio, firmware or game data. Output new local regular
files only. Test pattern is a static 4-colour geometric chart, not a game.
"""
import argparse, hashlib, json, struct
from pathlib import Path

def le16(n): return struct.pack('<H', n)
def sha(b): return hashlib.sha256(b).hexdigest()
class Code:
    def __init__(self, base):
        self.base=base; self.b=bytearray(); self.labels={}; self.refs=[]
    def e(self,*vals): self.b.extend(vals)
    def label(self,s):
        assert s not in self.labels
        self.labels[s]=self.base+len(self.b)
    def branch(self, op,s):
        self.e(op,0); self.refs.append((len(self.b)-1,s,True))
    def jump(self,op,s):
        self.e(op,0,0); self.refs.append((len(self.b)-2,s,False))
    def finish(self):
        for pos,s,rel in self.refs:
            v=self.labels[s]
            if rel:
                d=v-(self.base+pos+1); assert -128<=d<=127
                self.b[pos]=d&255
            else:self.b[pos:pos+2]=le16(v)
        return bytes(self.b)

def tile_index(x,y,h):
    # 8px tiles, border plus opposing blocks; asymmetrical top/bottom
    # bands expose orientation and scaling errors.
    if x in (0,31) or y in (0,h-1): return 0
    if y< h//3: return min(3, 1+(x-1)//10)
    if y< 2*h//3: return 0 if (x+y)&1 else 3
    return 3-min(2, (x-1)//10)

def sms():
    c=Code(0)
    c.e(0xf3,0xed,0x56,0x31,0xf0,0xdf) # DI; IM 1; LD SP,$DFF0
    def out(p,a):c.e(0x3e,a,0xd3,p)
    def reg(r,v):out(0xbf,v);out(0xbf,0x80|r)
    def addr(a):out(0xbf,a&255);out(0xbf,0x40|(a>>8))
    out(0x7f,0x9f); out(0x7f,0xbf); out(0x7f,0xdf); out(0x7f,0xff)
    # A read releases partial VDP command latch.
    c.e(0xdb,0xbf)
    for r,v in enumerate((4,0,0x0e,0xff,0xff,0x7e,0,0,0,0,0xff)):reg(r,v)
    addr(0)
    c.e(0x01,0,0x40) # LD BC,$4000
    c.label('clear')
    c.e(0xaf,0xd3,0xbe,0x0b,0x78,0xb1) # xor a; out ($be),a; dec bc; ld a,b; or c
    c.branch(0x20,'clear')
    out(0xbf,0); out(0xbf,0xc0)
    for color in (0,0x03,0x0c,0x30):out(0xbe,color) # black, red, green, blue
    addr(0)
    # 4 planar 4bpp tiles
    for t in range(4):
        for _ in range(8):
            for bit in range(4):out(0xbe,255 if t&(1<<bit) else 0)
    addr(0x3800)
    c.e(0x21,0,0x08,0x01,0x00,0x07) # HL $0800; BC 1792
    c.label('nametable')
    c.e(0x7e,0xd3,0xbe,0x23,0x0b,0x78,0xb1)
    c.branch(0x20,'nametable')
    addr(0x3f00);out(0xbe,0xd0) # SAT end marker in 192-line mode
    reg(1,0x40) # display on; interrupts disabled
    c.label('done');c.jump(0xc3,'done')
    code=c.finish(); assert len(code)<0x0800
    rom=bytearray(0x8000);rom[:len(code)]=code
    names=bytes(v for y in range(28) for x in range(32) for v in (tile_index(x,y,24) if y<24 else 0,0))
    assert len(names)==1792
    rom[0x0800:0x0800+len(names)]=names
    # Standard size/signature/region header fields only; homebrew serial 0.
    rom[0x7ff0:0x7ff8]=b'TMR SEGA'
    rom[0x7ffa:0x7ffc]=le16(sum(rom[:0x7ff0])&65535)
    rom[0x7fff]=0x4c # export Master System, 32KiB
    assert rom[0x7ff0:0x7ff8]==b'TMR SEGA' and struct.unpack('<H',rom[0x7ffa:0x7ffc])[0]==sum(rom[:0x7ff0])&65535
    return bytes(rom),{'core':'SMS, 32KiB ROM-only, 192-line mode 4','code_bytes':len(code),'checksum':rom[0x7ffa:0x7ffc].hex(),'save':'none'}

def nes():
    c=Code(0xc000)
    c.e(0x78,0xd8,0xa2,0xff,0x9a,0xe8) # SEI CLD LDX #$FF TXS INX
    def sta(a):c.e(0x8d,a&255,a>>8)
    def stx(a):c.e(0x8e,a&255,a>>8)
    def lda(a):c.e(0xa9,a)
    def bit(a):c.e(0x2c,a&255,a>>8)
    def paddr(a):lda(a>>8);sta(0x2006);lda(a&255);sta(0x2006)
    stx(0x2000);stx(0x2001);stx(0x4010);stx(0x4015)
    lda(0x40);sta(0x4017)
    bit(0x2002)
    for label in ('vblank1','vblank2'):
        c.label(label);bit(0x2002);c.branch(0x10,label) # BPL
    paddr(0x3f00)
    # universal backdrop and 3 tile colours, repeat for all palettes.
    for col in (0x0f,0x16,0x2a,0x12)*8:lda(col);sta(0x2007)
    paddr(0x2000)
    # four full pages 960 tiles +64 attribute bytes.
    for page in range(4):
        c.e(0xa2,0)
        label=f'page{page}'
        c.label(label)
        c.e(0xbd,0,0xc2+page);sta(0x2007);c.e(0xe8);c.branch(0xd0,label)
    bit(0x2002);lda(0);sta(0x2005);sta(0x2005);sta(0x2000)
    lda(0x0a);sta(0x2001) # background including leftmost 8 pixels
    c.label('done');c.jump(0x4c,'done')
    code=c.finish(); assert len(code)<0x200
    prg=bytearray(0x4000);prg[:len(code)]=code
    names=bytes(tile_index(x,y,30) for y in range(30) for x in range(32))+bytes(64)
    assert len(names)==1024
    prg[0x200:0x600]=names
    # All vectors to safe reset; interrupts disabled, no SRAM.
    prg[-6:]=le16(0xc000)*3
    chr=bytearray(0x2000)
    for t in range(4):
        chr[t*16:t*16+16]=bytes([255 if t&1 else 0]*8+[255 if t&2 else 0]*8)
    hdr=b'NES\x1a'+bytes((1,1,0,0,0,0,0,0,0,0,0,0))
    rom=hdr+prg+chr
    assert len(rom)==16+16384+8192 and rom[:8]==b'NES\x1a\x01\x01\0\0'
    return bytes(rom),{'core':'NES iNES NROM-128 (mapper 0), 16KiB PRG/8KiB CHR','code_bytes':len(code),'save':'none'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    info={}
    for name,build in [('CHR_R12_SMS_DIAG.sms',sms),('CHR_R12_NES_DIAG.nes',nes)]:
        rom,meta=build();path=a.output/name
        with path.open('xb') as f:f.write(rom)
        info[name]={'bytes':len(rom),'sha256':sha(rom),**meta}
    print(json.dumps(info,indent=2))
if __name__=='__main__':main()
