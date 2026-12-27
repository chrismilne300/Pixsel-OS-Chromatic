#!/usr/bin/env python3
"""Check generated ordinary 32KiB mapper-0 GB ROM header; no device access."""
import argparse,hashlib,json,pathlib
p=argparse.ArgumentParser()
p.add_argument('rom',type=pathlib.Path)
a=p.parse_args()
data=a.rom.read_bytes()
assert len(data)==32768,len(data)
assert data[0x147:0x14a] == bytes(3),data[0x147:0x14a].hex()
assert data[0x143] in (0,0x80),hex(data[0x143])
header=(-sum(data[0x134:0x14d])-25)&255
global_checksum=(sum(data[:0x14e])+sum(data[0x150:]))&65535
assert header==data[0x14d],(header,data[0x14d])
assert global_checksum==int.from_bytes(data[0x14e:0x150],'big')
print(json.dumps({'filename':a.rom.name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'header_title':data[0x134:0x143].rstrip(b'\0').decode('ascii'),'cgb_flag':hex(data[0x143]),'mapper':data[0x147],'rom_size_code':data[0x148],'ram_size_code':data[0x149],'header_checksum':hex(header),'global_checksum':hex(global_checksum),'checks':'PASS: header, size, mapper, RAM and checksums; no claim of physical compatibility'},indent=2))
