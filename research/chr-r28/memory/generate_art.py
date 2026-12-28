"""Extract original Pocket Milo UI07Z shelf font and hand sprite without artwork redraw."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]).resolve()
src=root/'shelf.py'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='8c5ba298e90331cde1c04ace4f0004d320a9b9ceaa8990690b7ca3786539ca8a'
sys.path.insert(0,str(root))
from shelf import font, sprite, draw, palettes
chars=' ABCDEFGHIJKLMNOPQRSTUVWXYZ'
tiles=bytearray()
for ch in chars:
    col=bytes.fromhex(font[ch])
    for y in range(8):
        v=sum(((b>>y)&1)<<(6-i) for i,b in enumerate(col)) if y<7 else 0
        # inherited color index 1; use original shelf palette
        tiles+=bytes([v,0])
hand=sprite(draw(1))
assert len(hand)==64
p=palettes()
print('font tile bytes',len(tiles),'hand bytes',len(hand),'palette',p[:8].hex())
def arr(name,data):
    return f'static const uint8_t {name}[]={{'+','.join(f'0x{v:02x}' for v in data)+'};\n'
Path('art.h').write_text(arr('milo_font',tiles)+arr('milo_hand',hand)+arr('milo_palette',p[:8]))
