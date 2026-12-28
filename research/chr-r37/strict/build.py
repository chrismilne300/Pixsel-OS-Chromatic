import re,sys,subprocess
from pathlib import Path
subprocess.run([sys.argv[1],'-Wm-yC','-Wl-m','-o','raw.gb','view.c','font.c'],cwd=Path(__file__).parent,check=True)
p=Path(__file__).parent
r=bytearray((p/'raw.gb').read_bytes());main=int(re.search(r'([0-9A-F]{8})\s+_main\b',(p/'raw.map').read_text())[1],16)
assert set(r[0x7f00:])<={0,255}
r[0x100:0x104]=bytes.fromhex('00c3007f');r[0x7f00:0x7f07]=bytes([0xf3,0x31,0xff,0xdf,0xc3,main&255,main>>8]);r[0x143]=0xc0
r[0x134:0x143]=b'PIXSEL R37C'.ljust(15,b'\0');r[0x14d]=(-sum(r[0x134:0x14d])-25)&255;r[0x14e:0x150]=b'\0\0';r[0x14e:0x150]=(sum(r)&65535).to_bytes(2,'big')
assert r[0x147:0x14a]==bytes(3)
Path(sys.argv[2]).write_bytes(r)
