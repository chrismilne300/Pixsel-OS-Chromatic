#!/usr/bin/env python3
"""PXA1 deterministic conversion, native tile layout, hostile-file checks."""
import hashlib, json, struct, sys, zlib
from pathlib import Path
from PIL import Image, ImageDraw
import PIL
import numpy as np
from pxa import *

def sha(b): return hashlib.sha256(b).hexdigest()
def rebuild(blob, offset, value, crc=False):
    b=bytearray(blob);b[offset]=value
    if crc:
        struct.pack_into("<I",b,12,zlib.crc32(b[HEADER.size:]))
    return bytes(b)

def malformed(blob):
    cases = {
        "empty":b"", "truncated":blob[:-1], "trailing":blob+b"\x00",
        "magic":rebuild(blob,0,0), "version":rebuild(blob,4,2),
        "width":rebuild(blob,5,63), "height":rebuild(blob,6,71),
        "palette_count":rebuild(blob,7,7),"payload_length":rebuild(blob,8,0),
        "reserved_header":rebuild(blob,10,1),"bad_crc":rebuild(blob,12,blob[12]^1),
        "bad_payload":rebuild(blob,136,blob[136]^1),
        "reserved_rgb_bit_crc_valid":rebuild(blob,17,blob[17]|128,True),
        "bad_attribute_crc_valid":rebuild(blob,64,6,True),
        "attr_flag_crc_valid":rebuild(blob,64,128,True)
    }
    for name,data in cases.items():
        try:
            decode_pxa(data)
        except ValueError:
            pass
        else:
            raise AssertionError(name)
    return sorted(cases)

def native_fixture():
    # Handcrafted palette, horizontal 0,1,2,3 repeats.
    # 01010101 low bitplane, 00110011 high bitplane confirms endian/order.
    p=struct.pack("<24H", *([0,31,992,31744]*6))
    b=pack_payload(p+bytes(72)+bytes([0x55,0x33])*576)
    out=decode_pxa(b)
    assert list(out.crop((0,0,8,1)).get_flattened_data())==[(0,0,0),(255,0,0),(0,255,0),(0,0,255)]*2
    assert all(out.getpixel((x,y))==out.getpixel((x%4,0)) for y in range(72) for x in range(64))
    return sha(b)
def trial(name,image,exact=False):
    blob=encode_pxa(image)
    assert blob==encode_pxa(image)
    palettes,attrs,tiles=validate_pxa(blob)
    assert len(blob)==1288 and len(attrs)==72 and len(tiles)==1152 and len(palettes)==48
    decoded=decode_pxa(blob)
    assert decoded.size==(64,72)
    assert len(set(decoded.get_flattened_data()))<=24
    # Each cell's pixels must be representable in one palette (<=4 colors).
    for y in range(0,72,8):
        for x in range(0,64,8):
            assert len(set(decoded.crop((x,y,x+8,y+8)).get_flattened_data()))<=4
    if exact:
        assert decoded.tobytes()==fit_image(image).tobytes()
    return dict(name=name,sha256=sha(blob),bytes=len(blob),deterministic=True,
                colors=len(set(decoded.get_flattened_data())),used_palette_indices=sorted(set(attrs)),
                exact_rgb=decoded.tobytes()==fit_image(image).tobytes(),malformed_rejected=malformed(blob))

def main():
    cases=[]
    # Inputs with <=4 exact native hues per tile; test near max size colors.
    solid=Image.new("RGB",(64,72),(255,0,0))
    cases.append(trial("solid red",solid,True))
    stripes=Image.new("RGB",(64,72));colors=[(0,0,0),(255,0,0),(0,255,0),(0,0,255)]
    for y in range(72):
        for x in range(64):stripes.putpixel((x,y),colors[x%4])
    cases.append(trial("native four-color stripes",stripes,True))
    alpha=Image.new("RGBA",(16,36),(0,255,0,0));ImageDraw.Draw(alpha).rectangle((5,10,10,25),fill=(0,0,255,255))
    cases.append(trial("transparent portrait",alpha))
    gradient=Image.fromarray(np.random.default_rng(23).integers(0,256,(80,96,3),dtype=np.uint8))
    cases.append(trial("random landscape",gradient))
    art=Path(sys.argv[1]);art_sha=sha(art.read_bytes())
    with Image.open(art) as image: cases.append(trial("owner original Milo branding",image))
    print(json.dumps(dict(format="PXA1",pillow=PIL.__version__,numpy=np.__version__,
       original_art_sha256=art_sha,handcrafted_plane_test_sha256=native_fixture(),cases=cases,
       malformed_cases_each=len(cases[0]["malformed_rejected"]),hardware_access=False),indent=2))
if __name__=="__main__":
    main()
