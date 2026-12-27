#!/usr/bin/env python3
"""Bounded static audit of exact recovered A21 code; unknown loader is out of scope."""
import hashlib, pathlib, sys
sys.path.insert(0,str(pathlib.Path(__file__).parent/'reused/source_a21'))
from build_fixture import build
sizes={
    0x00:1,0xF3:1,0x31:3,0xAF:1,0xEA:3,0xE0:2,0xF0:2,0xCB:2,0x28:2,
    0xFE:2,0x38:2,0x3E:2,0x21:3,0x01:3,0x22:1,0x0B:1,0x78:1,0xB1:1,
    0x20:2,0x11:3,0xCD:3,0xFA:3,0xA7:1,0x3D:1,0x30:2,0x2F:1,0xE6:2,
    0x47:1,0x4F:1,0x79:1,0x18:2,0xC3:3,0xC9:1,0x1A:1,0x13:1}
expected_sha=[
'5651bcd834dd057983515cbff29e2b54ac63ee0722cc3bc5bd2ff3a0202a334c',
'9625194e4cd042e9da23a8b396d0e3f740f0f37035536c92ca55b4f6f2b80dd1']
for color in False,True:
    rom,sym=build(color)
    ext='gbc' if color else 'gb'
    path=pathlib.Path(__file__).parent/'reused/source_a21/roms'/('Pixsel_Preference_Test.'+ext)
    assert path.read_bytes()==rom
    assert len(rom)==32768 and hashlib.sha256(rom).hexdigest()==expected_sha[color]
    assert rom[0x100:0x104]==b'\x00\xc3\x50\x01' and rom[0x147:0x14a]==bytes(3)
    pc=0x150
    decoded={}
    while pc<sym['tiles']:
        n=sizes[rom[pc]]
        decoded[pc]=rom[pc:pc+n]
        pc+=n
    assert pc==sym['tiles']
    starts=set(decoded)
    abs_writes=set()
    io_writes=set()
    indirect=[]
    calls=[]
    for pc,ins in decoded.items():
        op=ins[0]
        if op==0xCB:assert ins==b'\xcb\x7f'
        if op==0xEA:abs_writes.add(int.from_bytes(ins[1:],'little'))
        if op==0xE0:io_writes.add(0xff00+ins[1])
        if op==0x22:indirect.append(pc)
        if op==0xCD:
            dst=int.from_bytes(ins[1:],'little');calls.append((pc,dst))
            assert dst in [sym[k] for k in ['copy','flash_on','flash_off']]
            assert pc<sym['flash_on']
        if op in [0xC3,0xCD]:assert int.from_bytes(ins[1:],'little') in starts
        if op in [0x28,0x38,0x20,0x30,0x18]:
            assert pc+2+int.from_bytes(ins[1:],'little',signed=True) in starts
    assert abs_writes=={0xFFFF,0xC000,0xC001}|{0x9800+row*32+x for row in [14,16] for x in [3,7,11,15]}
    assert io_writes=={0xFF00,0xFF0F,0xFF10,0xFF11,0xFF12,0xFF13,0xFF14,0xFF24,0xFF25,0xFF26,0xFF40,0xFF42,0xFF43,0xFF47}|({0xFF4F,0xFF68,0xFF69} if color else set())
    assert indirect==([sym['clear_attr']+1] if color else [])+[sym['copy']+1]
    # Fixed SP and nonrecursive, single-level calls; direct call pushes two bytes.
    assert rom[0x150:0x154]==bytes.fromhex('F3 31 F0 DF')
    assert len([ins for ins in decoded.values() if ins[0]==0x31])==1
    assert rom[sym['copy']:sym['tiles']]==bytes.fromhex('1A 22 13 0B 78 B1 20 F8 C9')
    copy_args=[]
    for pc,dst in calls:
        if dst==sym['copy']:
            args=rom[pc-9:pc]
            assert args[0]==0x11 and args[3]==0x21 and args[6]==0x01
            hl=int.from_bytes(args[4:6],'little');bc=int.from_bytes(args[7:9],'little')
            de=int.from_bytes(args[1:3],'little')
            copy_args.append((de,hl,bc))
    assert copy_args==[(sym['tiles'],0x8000,336),(sym['map'],0x9800,1024)]
    if color:
        pc=sym['clear_attr']
        assert rom[pc-6:pc]==bytes.fromhex('21 00 98 01 00 04')
        assert rom[pc:pc+7]==bytes.fromhex('AF 22 0B 78 B1 20 F9')
    print(ext,'validated exact ROM hash and',len(decoded),'instructions')
    print(' direct writes:',','.join(f'{a:04X}' for a in sorted(abs_writes|io_writes)))
    print(' indirect writes: tiles 8000–814F; map 9800–9BFF'+(' in banks 0 and 1' if color else ''))
    print(' stack pushes: DFEE–DFEF (calls non-nested), no other memory-writing opcodes')
    print(' no cartridge address writes or serial SB/SC writes under standard GB mapping')
