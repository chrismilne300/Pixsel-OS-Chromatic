#!/usr/bin/env python3
"""Generate independent byte encoding of the R16 synthetic MBR fixture sector.
Not a host/device/media reader; no physical reference is asserted."""
import sys, pathlib, importlib, hashlib, zlib, json
p=pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0,str(p))
import r16_catalogue as r
# Same R16 generator reused; independent full-byte representation (vs compressed native fixture).
r.verify_pins()
cap,s,meta=r.make(32,True)
b=s[0]
assert len(b)==512 and b[-2:]==b'\x55\xaa'
crc=zlib.crc32(b)
pathlib.Path('r21_reference.h').write_text(
    '/* Generated: full-byte synthetic R16 MBR fixture reference; not a cart dump */\n'
    '#define R21_REF_CAP %duL\n#define R21_REF_CRC 0x%08xUL\n'%(cap,crc)+
    'static const uint8_t reference[512]={\n'+
    '\n'.join(','.join(str(v) for v in b[i:i+32])+',' for i in range(0,512,32))+'\n};\n')
print(json.dumps(dict(capacity=cap,lba=0,crc32=f'{crc:08x}',sha256=hashlib.sha256(b).hexdigest(),
 provenance='R16 synthetic MBR LBA0, independent byte encoding; not physical independent source'),indent=2))
