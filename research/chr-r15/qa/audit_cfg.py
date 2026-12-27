#!/usr/bin/env python3
"""Reuse R08 CFG walker on the original CHR-R15 prototype, not vendor firmware.
Static immediate-store checks only; dynamic pointer ranges are tested in emulator separately."""
import argparse,hashlib,json,sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('rom',type=Path)
p.add_argument('r14_boot_helpers',type=Path)
p.add_argument('--output',type=Path,default=Path(__file__).parent/'evidence/static-cfg.json')
a=p.parse_args()
helpers=a.r14_boot_helpers
sys.path.insert(0,str(helpers))
from chr_r08_kaico_cfg import walk,tests,gitblob
rom=a.rom.read_bytes()
table=(helpers/'Opcodes.json').read_bytes()
assert gitblob(table)=='6d5e4f309252ce6fa6b0716738ffdd5a1501747d'
assert gitblob((helpers/'chr_r08_kaico_cfg.py').read_bytes())=='292aad53a7954515574c2e275bad255635232e5c'
d=json.loads(table)['unprefixed'];lens=[d[f'0x{i:02X}']['bytes'] for i in range(256)];lens[0xcb]=2
tests(lens)
seen,conflicts,stops,_=walk(rom,lens)
assert not conflicts,sorted(conflicts)
assert not any(stops[k] for k in ('illegal','outside_or_header','truncated_or_header','indirect_jp')),stops
writes=[];indirect=[];pushes=[];sp_loads=[]
for pc,n in sorted(seen.items()):
    op=rom[pc]
    if op in (0xEA,0x08,0xE0):
        address=0xff00+rom[pc+1] if op==0xe0 else int.from_bytes(rom[pc+1:pc+3],'little')
        count=2 if op==8 else 1
        for addr in range(address,address+count):
            assert not (addr<0x8000 or 0xa000<=addr<0xc000 or addr in (0xff01,0xff02)),(pc,op,addr)
        writes.append(dict(pc=f'{pc:04X}',opcode=f'{op:02X}',address=f'{address:04X}',byte_count=count))
    # (HL)-memory destination classes: load r, INC/DEC, CB rotate or RES/SET (not BIT)
    if op in (0x02,0x12,0x22,0x32,0x34,0x35,0x36,0xe2) or 0x70<=op<=0x77 and op!=0x76 or op==0xcb and rom[pc+1]&7==6 and not 0x40<=rom[pc+1]<0x80:
        indirect.append(dict(pc=f'{pc:04X}',opcode=f'{op:02X}',comment='dynamic pointer not statically bounded here'))
    if op in (0xc5,0xd5,0xe5,0xf5,0xcd,0xc4,0xcc,0xd4,0xdc) or op&0xc7==0xc7:
        pushes.append(f'{pc:04X}')
    if op==0x31:
        sp_loads.append(dict(pc=f'{pc:04X}',SP=f'{int.from_bytes(rom[pc+1:pc+3],"little"):04X}'))
result=dict(rom_sha256=hashlib.sha256(rom).hexdigest(),cfg_tool_gitblob='292aad53a7954515574c2e275bad255635232e5c',opcode_table_gitblob='6d5e4f309252ce6fa6b0716738ffdd5a1501747d',reachable_starts=len(seen),conflicts=0,stops=dict(stops),immediate_stores=writes,indirect_store_sites=indirect,stack_write_sites=pushes,stack_pointer_immediates=sp_loads,cart_or_serial_immediate_store_count=0,limits='Static direct immediate stores only; indirect/stack sites listed, not proved bounded by this scanner. Actual emulator bus trace required.')
a.output.parent.mkdir(exist_ok=True)
a.output.write_text(json.dumps(result,indent=2)+'\n')
print('PASS',len(seen),'reachable starts;',len(writes),'immediate stores;',len(indirect),'indirect stores;',len(pushes),'stack write sites')
