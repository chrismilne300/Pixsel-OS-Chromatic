"""No-overlay fallback. The base file contains no actual capture bytes."""
from pathlib import Path
p=Path('R30-FIXTURE-DO-NOT-INSTALL.gb')
b=bytearray(p.read_bytes());assert len(b)==32768
for a in (0x7200,0x7220):
 assert b[a:a+3]==b'\xff'*3
 b[a:a+3]=bytes.fromhex('1ee1c9') # E=sticky/blocked, RET; no cart writes
b[0x14e:0x150]=b'\0\0'
b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
p.write_bytes(b)
