#!/usr/bin/env python3
"""Synthetic and in-memory tamper checks. Never create a modified firmware file."""
import argparse,json
from pathlib import Path
from audit_frames import crc_arc,crc_row,check_image,rows,read_exact

p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);a=p.parse_args()
assert crc_arc(b'123456789')==0xbb3d
body=b'example frame payload';prefix=b'\xff'*6
c=crc_arc(prefix+body).to_bytes(2,'little')
assert crc_row(body,prefix,c)
assert not crc_row(bytes([body[0]^1])+body[1:],prefix,c)
orig=rows(read_exact(a.candidate,'candidate'))
assert check_image(orig)[0]['main_frames_crc_passed']==11072
# These in-memory row mutations are used only to show review rejection.
# No modified files or artifacts are written, no attempt to recompute CRC.
def flip(line,offset):
    a=bytearray(line);a[offset]^=1;return bytes(a)
variants=[
    ('header target',4,7),
    ('first grid payload',12,0),
    ('middle grid CRC byte',12+5000,59),
    ('last grid padding',12+11071,66),
    ('main terminator CRC',11084,18),
    ('slot 5 CRC',11084+6,-18),
    ('BSRAM first frame',11084+12,0),
    ('BSRAM later frame CRC',11084+13,18),
    ('BSRAM terminator',11084+780,18),
    ('footer usercode',len(orig)-5,7),
]
for name,idx,offset in variants:
    trial=list(orig);trial[idx]=flip(trial[idx],offset)
    try:check_image(trial)
    except ValueError:pass
    else:raise AssertionError(f'accepted changed {name}')
print(json.dumps({'known_crc_vector':'PASS','synthetic_payload_crc_tests':2,
                  'original_exact_stream':'PASS','in_memory_tamper_rejections':len(variants),
                  'tamper_cases':[v[0] for v in variants],
                  'changed_firmware_files_written':0,'hardware_calls':0},indent=2))
