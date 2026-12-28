#!/usr/bin/env python3
"""Run pinned R22 CRC trial at candidate packed-layout location.
Usage: python relocated_crc_replay.py OWNER.zip libsameboy.so R22_SECTOR_DIR
No physical access and no output ROM.
"""
from pathlib import Path
from hashlib import sha256
import sys
prior=Path(sys.argv.pop(3)).resolve()
pins={"native_crc.py":"a93bf28e1773ac13f16a1fbe7d7febe136752436a7cfc6463562b35d0cfcdcbe","test_native_crc.py":"a092fb6d145849e0d0bb3439689a86f09245926845d1cb73f0fc9242c48e7aec","replay_setup.py":"badaa9f86d2028a35f281755b9942b37182944a272c0934844c682a32bb716c9"}
for n,d in pins.items():assert sha256((prior/n).read_bytes()).hexdigest()==d,n
sys.path.insert(0,str(prior))
p=prior/'test_native_crc.py'
s=p.read_text()
assert s.count("0x4000")==5
s=s.replace("0x4000","0x7cd0")
exec(compile(s,str(p),"exec"),dict(__name__="__main__",__file__=str(p)))
