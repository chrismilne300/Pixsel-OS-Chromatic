"""Static owner-capture route qualification; reads local file, emits only summary.
No physical device API, no ROM output. Owner capture was not integrity-qualified.
"""
from pathlib import Path
from hashlib import sha256
from zlib import crc32
import json,sys
b=Path(sys.argv[1]).read_bytes()
assert sha256(b).hexdigest()=="2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd"
# Exact stock mapper name table from owner input (each NUL-terminated).
start,end=0x596c,0x598a
names=b[start:end].split(b'\0')[:-1]
assert names==[b'????',b'MBC1',b'MBC2',b'MBC3',b'ROM ',b'MBC5']
# Menu builder populates pointers to all names, including low-byte + high-byte writes.
for opcode in ['366c233659','3e7102033e5902','3676233659','367b233659','3680233659','3685233659']:
 assert bytes.fromhex(opcode) in b[0x55e0:0x563f]
assert b[0x572b:0x572d]==bytes.fromhex('3606') # six mapper choices
assert b[0x5734:0x5737]==bytes.fromhex('3e0802') # 8 ROM sizes
assert b[0x573d:0x5740]==bytes.fromhex('3e0402') # 4 RAM sizes
assert b[0x5747:0x574a]==bytes.fromhex('3e0202') # 2 save choices
# Known game start vector and WRAM handoff.
assert b[0x557e:0x5581]==bytes.fromhex('cd4002')
assert b[0x0240:0x0243]==bytes.fromhex('c3a705')
assert b[0x05c0:0x05d1]==bytes.fromhex('21d1051100c006002a12130520fac300c0')
assert crc32(b[0x05d1:0x06d1])==0x597d9828
assert b[0x05d1:0x05e1]==bytes.fromhex('3e07ea00bf79f608ea80bf3e11c30001')
assert b[0x100:0x103]==bytes.fromhex('c38002')
assert b[0x0297:0x029a]==bytes.fromhex('c3344b')
# Known SD mode register path selects 2, not launch configuration selector 7.
assert b[0x03e6:0x03f5]==bytes.fromhex('ea13023e02ea00bffa1302ea80bfc9')
print(json.dumps({'owner_capture_sha256':sha256(b).hexdigest(),'mapper_options':[x.decode().strip() for x in names],
 'options_bound':len(names),'ordinary_game_handoff':{'call':'557E','vector':'0240','entry':'05A7','trampoline_source':'05D1','trampoline_dest':'C000','trampoline_bytes':256,'crc32':'597D9828','selector':7,'force_config_bit3':True,'next_pc':'0100'},
 'stock_reset_entry':'0280','stock_menu_continuation':'4B34','sd_selector':2,'os_mode_menu_option_found':False,'exact_physical_decode_qualified':False,'physical_access':False,'rom_emitted':False},indent=2))
