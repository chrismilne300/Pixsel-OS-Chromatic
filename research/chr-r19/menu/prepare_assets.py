#!/usr/bin/env python3
"""Generate native catalogue tiles from exact R15/Pocket Milo art."""
import hashlib, json, pathlib, sys
d=pathlib.Path(sys.argv[1])
raw=bytes.fromhex((d/'milo_tiles_A0_FF.hex').read_text())
assert len(raw)==1536 and hashlib.sha256(raw).hexdigest()=='4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c'
glyphs=json.loads((d/'milo_font_native.json').read_text())
lut=[glyphs.get(chr(i),glyphs['?'])['index']-0xa0 for i in range(128)]
tiles=bytearray(bytes(x^255 for x in raw)+raw)
# Original new 5x7 monochrome bitmaps, normal and inverse. Retain every native
# Milo tile and supply missing legitimate SFN punctuation; never silently mask
# an actual filename as '?'. Small centred dot is used instead of native miss.
punct={
    '.': [0,0,0,0,0,12,12],
    '~': [0,0,0,10,21,0,0],
    '$': [4,15,20,14,5,30,4],
    '!': [4,4,4,4,4,0,4],
    '#': [10,10,31,10,31,10,10],
    '%': [17,2,4,8,16,0,17],
    '&': [12,18,20,8,21,18,13],
    "'": [4,4,8,0,0,0,0],
    '(': [2,4,8,8,8,4,2],
    ')': [8,4,2,2,2,4,8],
    '@': [14,17,23,21,23,16,14],
    '`': [8,4,2,0,0,0,0],
    '{': [6,8,8,16,8,8,6],
    '}': [12,2,2,1,2,2,12],
}
for c,rows in punct.items():
    if c in glyphs:continue
    lut[ord(c)]=len(tiles)//16
    dot=bytes(j for x in rows+[0] for j in (x<<1,x<<1))
    tiles+=dot+bytes(x^255 for x in dot)
safe="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-~$!#%&'()@^`{}."
assert all(c in glyphs or c in punct for c in safe)
assert len(tiles)%16==0 and len(tiles)//16<=256
# Ensure each supported punctuation has a unique normal bitmap.
signs="_-~$!#%&'()@^`{}."
assert len({bytes(tiles[lut[ord(c)]*16:lut[ord(c)]*16+16]) for c in signs})==len(signs)
def arr(name,b):
    return 'static const uint8_t '+name+'['+str(len(b))+'] = {\n' + ',\n'.join(','.join(str(j) for j in b[i:i+32]) for i in range(0,len(b),32))+'\n};\n'
pathlib.Path(sys.argv[2]).write_text('/* Generated; exact R15-derived tiles and original SFN punctuation. */\n#define NATIVE_TILE_COUNT '+str(len(tiles)//16)+'u\n'+arr('native_tiles',tiles)+arr('glyph_lut',lut))
