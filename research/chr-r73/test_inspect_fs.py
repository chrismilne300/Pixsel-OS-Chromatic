#!/usr/bin/env python3
"""Synthetic exact packed-byte and fail-closed header tests; no real image."""
import tempfile
from pathlib import Path
from inspect_fs import inspect, verify, EXPECTED, sha

def line(n,l):return f'{n:0{8*l}b}'.encode()
idline=line((6<<56)|0x0001281b,8)
opt=line(0x10<<56,8)
security=line(0x0b<<24,4)
end=line((0x3b<<24)|(1<<23)|1,4)
data=b'1010101001010101'
def fs(parts):return b'// fixture\r\n'+b'\r\n'.join(parts)+b'\r\n'
sample=fs([idline,opt,security,end,data])
i,packed=inspect(sample)
assert packed==bytes.fromhex('060000000001281b10000000000000000b0000003b800001aa55')
assert i['crc_header_enabled'] and i['security_header_present'] and i['observed_post_header_lines']==1
assert inspect(fs([idline,opt,end,data]))[0]['security_header_present'] is False
bad=[
    fs([idline,opt,security,end,b'0101010']),
    fs([idline,opt,security,end,b'00102001']),
    fs([line((6<<56)|0x1234,8),opt,security,end,data]),
    fs([idline,opt,security,line(0x3b<<24,4),data]),
    fs([idline,line((0x10<<56)|(1<<12),8),security,end,data]),
    fs([idline,opt,security,end]),
    fs([idline,opt,security]),
    fs([idline,idline,opt,security,end,data]),
    fs([idline,opt,security,end,b'',data]),
    fs([idline,opt,security,b'01110111',data]),
    fs([idline,opt,b'00001011',end,data]),
]
for raw in bad:
    try:inspect(raw)
    except ValueError:pass
    else:raise AssertionError('bad fixture accepted')
# exact receipt gate tested with synthetic pin set, no substitution in real CLI
old=EXPECTED.copy()
with tempfile.TemporaryDirectory() as d:
    paths=[Path(d)/f for f in ('stock.fs','candidate.fs','candidate.bin')]
    raws=[fs([idline,opt,end,b'1111111100000000']),sample,packed]
    for kind,path,raw in zip(EXPECTED,paths,raws):
        path.write_bytes(raw);EXPECTED[kind]=(len(raw),sha(raw))
    r=verify(*paths)
    assert r['candidate_bin']['equals_packed_msb_fs'] and not r['candidate_matches_stock'] and r['hardware_authorized'] is False
    for path in paths:
        raw=path.read_bytes();path.write_bytes(raw+b'x')
        try:verify(*paths)
        except ValueError:pass
        else:raise AssertionError('tampered input accepted')
        path.write_bytes(raw)
EXPECTED.update(old)
print('PASS: 17 offline fixture cases (2 header positives, 11 rejections, 1 exact file comparison, 3 tamper rejections); no actual FS files or device operations.')
