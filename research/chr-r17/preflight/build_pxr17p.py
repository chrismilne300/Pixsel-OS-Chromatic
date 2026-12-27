#!/usr/bin/env python3
"""Stock-mode ROM entry preflight, CHR-R17P. No SD or cartridge/serial operations."""
import json, hashlib, argparse
from pathlib import Path
from a21_build_fixture import ASM,MARKER
HERE=Path(__file__).resolve().parent
EXPECTED_PREFIX=0x3DE6E51B
EXPECTED_FULL=0xEE9F73DB
RAW_SHA='4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c'
def sha(b):return hashlib.sha256(b).hexdigest()
def build(raw,font):
    assert len(raw)==1536 and sha(raw)==RAW_SHA
    glyph={k:v['index']-0xa0 for k,v in font.items()}
    tiles=bytes(v^255 for v in raw)+raw
    def page(match):
        m=bytearray(576)
        m[:20]=bytes([0x51]+[0x52]*18+[0x53])
        m[17*32:17*32+20]=bytes([0x56]+[0x57]*18+[0x58])
        def put(y,s='',inv=False,center=False):
            assert len(s)<=18,s
            if center:s=s.center(18)
            m[y*32:y*32+20]=bytes([0x54])+bytes(glyph[c]+96*inv for c in s.ljust(18))+bytes([0x55])
        for y in range(1,17):put(y)
        put(1,'PIXSEL OS R17P',True,True)
        put(2,'KAICO BOOT CHECK',False,True)
        put(4,'WRAM C000 C0FF')
        put(5,'CRC32 00000000')
        put(6,'FIRST16 00000000')
        put(8,'HL 0000 DE 0000')
        put(9,'ENTRY C 00')
        put(11,'CRC MATCH' if match else 'CRC DIFFERENT',True,True)
        put(12,'NOT A DEVICE ID' if match else 'INCONCLUSIVE',False,True)
        put(14,'MODE UNPROVEN',False,True)
        put(15,'NO SD ACCESS',True,True)
        put(16,'POWER OFF TO EXIT',False,True)
        return m
    a=ASM(0x150)
    def save(addr):a.b(0xEA,addr&255,addr>>8)
    def load(addr):a.b(0xFA,addr&255,addr>>8)
    a.b(0xF3);save(0xC100)
    for op,addr in zip((0x7C,0x7D,0x7A,0x7B,0x79,0x78),range(0xC101,0xC107)):
        a.b(op);save(addr)
    a.ld16(0x31,0xDFF0)
    # CRC32 reflected polynomial, entirely CPU internal plus WRAM reads.
    a.ld16(0x01,0xFFFF);a.ld16(0x11,0xFFFF);a.ld16(0x21,0xC000)
    a.lab('crc_byte');a.b(0x2A,0xAB,0x5F)
    for bit in range(8):
        a.b(0xCB,0x38,0xCB,0x19,0xCB,0x1A,0xCB,0x1B);a.jr(0x30,'no_xor_'+str(bit))
        for op,poly,dst in ((0x7B,0x20,0x5F),(0x7A,0x83,0x57),(0x79,0xB8,0x4F),(0x78,0xED,0x47)):
            a.b(op,0xEE,poly,dst)
        a.lab('no_xor_'+str(bit))
    a.b(0x7D,0xFE,16);a.jr(0x20,'check_end')
    for op,addr in zip((0x7B,0x7A,0x79,0x78),range(0xC110,0xC114)):
        a.b(op,0x2F);save(addr)
    a.lab('check_end');a.b(0x7D,0xA7);a.abs(0xC2,'crc_byte')
    for op,addr in zip((0x7B,0x7A,0x79,0x78),range(0xC114,0xC118)):
        a.b(op,0x2F);save(addr)
    for i,v in enumerate(EXPECTED_PREFIX.to_bytes(4,'little')+EXPECTED_FULL.to_bytes(4,'little')):
        load(0xC110+i);a.b(0xFE,v);a.jr(0x20,'different')
    a.b(0x3E,1);a.jr(0x18,'status')
    a.lab('different');a.b(0xAF)
    a.lab('status');save(0xC118)
    # Recovered R15/A21 graphics sequence; no mapper or save access.
    a.b(0xAF,0xEA,0xFF,0xFF,0xE0,0x0F)
    a.b(0xF0,0x40,0xCB,0x7F);a.jr(0x28,'lcd_off')
    a.lab('wait_initial_vblank');a.b(0xF0,0x44,0xFE,144);a.jr(0x38,'wait_initial_vblank')
    a.lab('lcd_off');a.ldh(0x40,0)
    a.abs(0x11,'tiles');a.ld16(0x21,0x8000);a.ld16(0x01,len(tiles));a.call('copy')
    a.ld16(0x21,0x9800);a.ld16(0x01,1024)
    a.lab('clear_map');a.b(0xAF,0x22,0x0B,0x78,0xB1);a.jr(0x20,'clear_map')
    for port,v in ((0x42,0),(0x43,0),(0x47,0xE4),(0x26,0)):a.ldh(port,v)
    load(0xC118);a.b(0xA7);a.jr(0x28,'select_diff');a.abs(0x11,'page_match');a.jr(0x18,'paint')
    a.lab('select_diff');a.abs(0x11,'page_diff')
    a.lab('paint');a.ld16(0x21,0x9800);a.ld16(0x01,576);a.call('copy')
    def field(row,col,values):
        for i,addr in enumerate(values):
            load(addr);a.ld16(0x21,0x9800+row*32+1+col+i*2);a.call('hexbyte')
    field(5,6,[0xC117,0xC116,0xC115,0xC114])
    field(6,8,[0xC113,0xC112,0xC111,0xC110])
    field(8,3,[0xC101,0xC102])
    field(8,11,[0xC103,0xC104])
    field(9,8,[0xC105])
    a.ldh(0x40,0x91)
    a.lab('loop');a.jr(0x18,'loop')
    a.lab('hexbyte');a.b(0x4F,0xCB,0x37,0xE6,15);a.call('hexnibble');a.b(0x79,0xE6,15)
    # fall through into hexnibble; convert A using recovered tiles, preserve C.
    a.lab('hexnibble');a.b(0xE5);a.abs(0x21,'digits');a.b(0x5F,0x16,0,0x19,0x7E,0xE1,0x22,0xC9)
    a.lab('copy');a.b(0x1A,0x22,0x13,0x0B,0x78,0xB1);a.jr(0x20,'copy');a.b(0xC9)
    a.lab('code_end');a.lab('digits');a.b(*(glyph[c] for c in '0123456789ABCDEF'))
    a.lab('tiles');a.b(*tiles);a.lab('page_match');a.b(*page(True));a.lab('page_diff');a.b(*page(False));a.lab('payload_end')
    rom=bytearray(32768);rom[0x100:0x104]=bytes([0,0xC3,0x50,1]);rom[0x104:0x134]=MARKER;rom[0x134:0x13A]=b'PX17P ';rom[0x144:0x146]=b'00';rom[0x146:0x14D]=bytes([0,0,0,0,1,0x33,0])
    code=a.finalize();rom[0x150:0x150+len(code)]=code
    rom[0x14D]=(-sum(rom[0x134:0x14D])-25)&255
    rom[0x14E:0x150]=(sum(rom)&65535).to_bytes(2,'big')
    assert len(rom)==32768 and rom[0x147:0x14A]==bytes(3)
    return bytes(rom),a.labels
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=HERE/'PXR17P.gb');args=p.parse_args()
    rom,labels=build(bytes.fromhex((HERE/'milo_tiles_A0_FF.hex').read_text()),json.loads((HERE/'milo_font_native.json').read_text()))
    args.out.write_bytes(rom)
    receipt={'rom':args.out.name,'sha256':sha(rom),'bytes':len(rom),'expected_full_crc32':f'{EXPECTED_FULL:08X}','expected_prefix_crc32':f'{EXPECTED_PREFIX:08X}','symbols':{k:f'{v:04X}' for k,v in labels.items()},'physical_test':'not performed','scope':'volatile WRAM boot snapshot only; no SD access or cart writes'}
    (args.out.parent/'build_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(receipt['sha256'])
if __name__=='__main__':main()
