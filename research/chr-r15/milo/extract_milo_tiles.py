#!/usr/bin/env python3
"""Recover only owner-authored Pocket Milo native font/control tiles from exact UI07Y archive."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile

ARCHIVE_SHA="951a8684e5070cdf6a53d877436c79cc82ae94f3827d1e136e8327d104c31975"
ROM_SHA="364d4152acd019a2c2163bd57927479799d9ed4847b4b529c367b1544401dc5a"
TILES_SHA="4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c"
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("owner_archive",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    assert sha(a.owner_archive.read_bytes())==ARCHIVE_SHA
    with ZipFile(a.owner_archive) as z:
        info=z.getinfo("checkpoints/UI07Y/Milo_UI07Y_EXPERIMENTAL.gbc")
        assert info.file_size==262144
        rom=z.read(info)
        assert sha(rom)==ROM_SHA
    tiles=rom[0xb9a2:0xbfa2]
    assert len(tiles)==1536 and sha(tiles)==TILES_SHA
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'milo_tiles_A0_FF.bin').write_bytes(tiles)
    # Text asset for versioning with the native renderer source, one tile/line (A0..FF).
    (a.out/'milo_tiles_A0_FF.hex').write_text('\n'.join(tiles[i:i+16].hex() for i in range(0,len(tiles),16))+'\n')
    print('MILO_UI07Y_NATIVE_FONT_CONTROLS_PASS',len(tiles),sha(tiles))
if __name__=='__main__':main()
