#!/usr/bin/env python3
"""Pixsel optional cover art encoder and strict host decoder (no device I/O).

Adapts Pocket Milo convert_logo.py's weighted nearest-native-color
calculation and row-major 2bpp packing. Its logo-only region and color
overrides are intentionally removed. Image is aspect-fit, never cropped.
"""
import argparse
from pathlib import Path
import struct
import zlib
from PIL import Image, ImageOps
import numpy as np

WIDTH, HEIGHT, PAL_COUNT = 64, 72, 6
PAL_BYTES, ATTR_BYTES, TILE_BYTES = 48, 72, 1152
PAYLOAD_BYTES = PAL_BYTES + ATTR_BYTES + TILE_BYTES
HEADER = struct.Struct("<4sBBBBHHI")
TOTAL_BYTES = HEADER.size + PAYLOAD_BYTES

def validate_pxa(blob):
    """Fail closed on unsupported dimensions, bad CRC, reserved bits or length."""
    if len(blob) != TOTAL_BYTES:
        raise ValueError("bad length")
    magic, version, width, height, count, length, reserved, crc = HEADER.unpack_from(blob)
    if (magic, version, width, height, count, length, reserved) != (
        b"PXA1", 1, WIDTH, HEIGHT, PAL_COUNT, PAYLOAD_BYTES, 0):
        raise ValueError("unsupported PXA header")
    payload = blob[HEADER.size:]
    if zlib.crc32(payload) != crc:
        raise ValueError("CRC32 mismatch")
    palettes, attrs, tiles = (payload[:PAL_BYTES],
        payload[PAL_BYTES:PAL_BYTES+ATTR_BYTES],
        payload[PAL_BYTES+ATTR_BYTES:])
    if any(v & 0x80 for v in palettes[1::2]):
        raise ValueError("reserved RGB555 bit set")
    if any(a >= PAL_COUNT for a in attrs):
        raise ValueError("palette index outside 0..5")
    return palettes, attrs, tiles

def pack_payload(payload):
    if len(payload) != PAYLOAD_BYTES:
        raise ValueError("invalid payload length")
    blob = HEADER.pack(b"PXA1", 1, WIDTH, HEIGHT, PAL_COUNT,
                      len(payload), 0, zlib.crc32(payload)) + payload
    validate_pxa(blob)
    return blob

def rgb5_to_8(pal):
    return (pal * 255 + 15) // 31

def fit_image(image):
    image = ImageOps.exif_transpose(image).convert("RGBA")
    background = Image.new("RGBA", (WIDTH, HEIGHT), (255,255,255,255))
    small = ImageOps.contain(image, (WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    background.alpha_composite(small, ((WIDTH-small.width)//2,(HEIGHT-small.height)//2))
    return background.convert("RGB")

def candidate_palette(tile):
    # Derive candidates from each tile using well-established Pillow quantization.
    rgb = Image.fromarray(tile.reshape(8,8,3).astype(np.uint8))
    quantized = rgb.quantize(colors=4, method=Image.Quantize.MEDIANCUT,
                             dither=Image.Dither.NONE)
    colors = quantized.getpalette()
    used = np.unique(np.asarray(quantized)).tolist()
    pal = np.array([colors[i*3:i*3+3] for i in used], np.int32)
    pal = (pal*31+127)//255
    # Deterministic dark-to-light sorting, pad low-color tiles to four entries.
    pal = sorted({tuple(row) for row in pal},
                 key=lambda c:(3*c[0]+4*c[1]+2*c[2],c))
    pal += [pal[-1]]*(4-len(pal))
    return pal

def encode_pxa(image):
    fitted = fit_image(image)
    # Adapted Pocket Milo convert_logo.py: 8x8 tiles of 64 RGB samples;
    # weighted nearest color and native row-by-row 2bpp bitplane pack.
    s = np.array(fitted, np.int32).reshape(9,8,8,8,3).transpose(0,2,1,3,4).reshape(72,64,3)
    candidates = np.array([candidate_palette(tile) for tile in s], np.int32)
    candidates = np.unique(candidates,axis=0)
    p8 = rgb5_to_8(candidates)
    err = (((s[:,None,:,None,:]-p8[None,:,None,:,:])**2)*[3,4,2]).sum(-1)
    cost = err.min(axis=3).sum(axis=2)
    # Greedily choose palettes that reduce total per-tile squared error.
    # Ties resolve to the first lexicographically sorted candidate.
    best = np.full(72, np.iinfo(np.int64).max//72, np.int64)
    selected = []
    for _ in range(min(PAL_COUNT,len(candidates))):
        totals = np.minimum(best[:,None],cost).sum(axis=0)
        totals[selected] = np.iinfo(np.int64).max
        pick = int(totals.argmin())
        selected.append(pick)
        best = np.minimum(best,cost[:,pick])
    selected += [selected[-1]]*(PAL_COUNT-len(selected))
    chosen = candidates[selected]
    err = err[:,selected]
    idx = err.min(axis=3).sum(axis=2).argmin(axis=1)
    col = err[np.arange(72),idx].argmin(axis=2).reshape(72,8,8)
    planes = np.packbits(np.stack([col&1,col>>1],axis=2),axis=-1).tobytes()
    pals = (chosen@[1,32,1024]).astype("<u2").tobytes()
    return pack_payload(pals+idx.astype(np.uint8).tobytes()+planes)

def decode_pxa(blob):
    palettes, attrs, tiles = validate_pxa(blob)
    rgb = Image.new("RGB",(WIDTH,HEIGHT))
    words = struct.unpack("<24H",palettes)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            t = (y//8)*8+x//8
            a = attrs[t]
            lo,hi = tiles[t*16+2*(y%8):t*16+2*(y%8)+2]
            idx = ((lo>>(7-x%8))&1) + 2*((hi>>(7-x%8))&1)
            c = words[a*4+idx]
            rgb.putpixel((x,y), tuple((((c>>j)&31)*255+15)//31 for j in (0,5,10)))
    return rgb

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command",required=True)
    enc = sub.add_parser("encode")
    enc.add_argument("image",type=Path); enc.add_argument("out",type=Path)
    dec = sub.add_parser("decode")
    dec.add_argument("cover",type=Path); dec.add_argument("out",type=Path)
    args=p.parse_args()
    if args.command=="encode":
        with Image.open(args.image) as image:
            blob=encode_pxa(image)
        with args.out.open("xb") as dst:
            dst.write(blob)
    else:
        decoded=decode_pxa(args.cover.read_bytes())
        # Local preview only; refuse to overwrite output.
        with args.out.open("xb") as dst:
            decoded.save(dst,format="PNG")

if __name__ == "__main__":
    main()
