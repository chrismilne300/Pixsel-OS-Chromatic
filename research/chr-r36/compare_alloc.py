#!/usr/bin/env python3
"""Compare owner and vendor allocation layouts using only local ROM/ZIP inputs."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import argparse,json
p=argparse.ArgumentParser();p.add_argument('capture',type=Path);p.add_argument('vendorzip',type=Path);a=p.parse_args()
owner=a.capture.read_bytes()
with ZipFile(a.vendorzip) as z: vendor=z.read('EDGB/GBOS.GB')
rows=[]
for name,b,start,mount,allocator,base,ptr,expected in [
 ('owner',owner,0x4B7C,0x1505,0x4CC4,0xC179,0xC15A,[0xD6A2,0xD4A2,0xC4A2]),
 ('vendor',vendor,0x490E,0x10E1,0x4A78,0xC056,0xC036,[0xD57F,0xD37F,0xC37F])]:
 assert len(b)==32768
 le=lambda x:x.to_bytes(2,'little')
 heap=base+0x1800
 assert b[start:start+8]==b'\x21'+le(heap)+b'\x36\x00\x23\x36\x18'
 assert b[start+11:start+18]==b'\x21\xD7\x00\xE5\xCD'+le(allocator)
 assert b[allocator:allocator+3]==b'\x21'+le(heap)
 assert b[allocator+0x32:allocator+0x3a]==bytes([0x3e,base&255,0x86,0x47,0x3e,base>>8,0x23,0x8e])
 count=0x1800-0xd7; predicted=[]
 for j,size in enumerate([0x200,0x200,0x1000]):
  seq=b'\x21'+le(size)+b'\xE5\xCD'+le(allocator)+b'\xF1\x21'+le(ptr+2*j)+b'\x73\x23\x72'
  off=mount+2+j*14
  assert b[off:off+14]==seq,(name,hex(off),b[off:off+14].hex(),seq.hex())
  count-=size;predicted.append(base+count)
 assert predicted==expected
 rows.append(dict(name=name,sha256=sha256(b).hexdigest(),startup=f'{start:04X}',allocator=f'{allocator:04X}',mount=f'{mount:04X}',heap_base=f'{base:04X}',heap_counter_addr=f'{heap:04X}',pointer_variables=[f'{ptr+j*2:04X}' for j in range(3)],derived_pointer_values=[f'{v:04X}' for v in predicted]))
print(json.dumps({'status':'PASS','scope':'offline allocation pattern and calculation only','results':rows},indent=2))
