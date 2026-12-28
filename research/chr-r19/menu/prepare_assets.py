#!/usr/bin/env python3
"""Generate native catalogue tiles from exact R15/Pocket Milo art."""
import hashlib, json, pathlib, sys
d=pathlib.Path(sys.argv[1])
raw=bytes.fromhex((d/'milo_tiles_A0_FF.hex').read_text())
assert len(raw)==1536 and hashlib.sha256(raw).hexdigest()=='4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c'
glyphs=json.loads((d/'milo_font_native.json').read_text())
lut=[glyphs.get(chr(i),glyphs['?'])['index']-0xa0 for i in range(128)]
# Dot is required for exact 8.3 filenames. Native set contains no period;
# append original new dot tile (normal/inverse) without replacing native tiles.
dot=bytes(10)+bytes([0x18,0x18,0x18,0x18,0,0])
lut[ord('.')]=192
tiles=bytes(x^255 for x in raw)+raw+dot+bytes(x^255 for x in dot)
def arr(name,b):
    return 'static const uint8_t '+name+'['+str(len(b))+'] = {\n' + ',\n'.join(','.join(str(j) for j in b[i:i+32]) for i in range(0,len(b),32))+'\n};\n'
pathlib.Path(sys.argv[2]).write_text('/* Generated; 192 exact R15-derived tiles and 2 new dot tiles. */\n'+arr('native_tiles',tiles)+arr('glyph_lut',lut))
