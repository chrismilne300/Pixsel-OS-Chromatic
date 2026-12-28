#!/usr/bin/env python3
"""Offline exact-archive static evidence and a synthetic fetch-liveness model.
Does not execute, modify, emit or install vendor code; cannot access any physical device.
Model does not make a physical mapper assertion. No register recipe output.
"""
import argparse,json,sys
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile


def synthetic_fetch_trace(lens,b):
    """Model only scheduled fetch bytes and copy destinations, no instruction execution.
    Return first future fetch per copied address under hypothetical coherent read/write.
    Trace is conditional on original routine retaining its functionality.
    """
    written=set(); hazards={}; total=0
    def fetchs(*pcs):
        for pc in pcs:
            for a in range(pc,pc+lens[b[pc]]):
                if a in written: hazards.setdefault(a,total)
    fetchs(0x29a,0x29c,0x29f,0x2a2,0x2a5)
    for bank in range(8):
        fetchs(0x2a7,0x2a8,0x2ab)
        start=0x216 if bank==0 else 0
        for offset in range(start,0x1000):
            fetchs(0x2ac,0x2ad)
            dest=bank*0x1000+offset
            written.add(dest);total+=1
            fetchs(0x2ae,0x2af)
            if (offset&0xff)==0xff:
                fetchs(0x2b1,0x2b2,0x2b3,0x2b5)
        fetchs(0x2b7,0x2ba,0x2bb,0x2bd)
    fetchs(0x2bf,0x2c1,0x2c4,0x2c7)
    assert total==0x8000-0x216
    assert written==set(range(0x216,0x8000))
    assert sorted(hazards)==list(range(0x2a7,0x2ca))
    assert min(hazards,key=hazards.get)==0x2ac and min(hazards.values())==151
    # Exhaustive single-byte synthetic replacement classes in the activation routine.
    # Unified fetch model flags future fetch of changed byte. Separate fetch model never
    # observes a destination change prior to final transfer. Neither predicts actual cart.
    mutations=list(range(0x29a,0x2ca));bad=[a for a in mutations if a in hazards]
    assert len(mutations)==48 and len(bad)==35
    assert hazards[0x2a7]==0x1000-0x216
    assert hazards[0x2c9]==total
    return {'copy_bytes':total,'activation_code_bytes':len(mutations),'live_overwritten_fetch_bytes':len(hazards),
            'live_overwritten_fetch_range':'02A7..02C9','first_overwritten_code_fetch':'02AC',
            'first_hazard_after_copied_bytes':min(hazards.values()),'first_later_bank_setup_hazard_after_copied_bytes':hazards[0x2a7],
            'synthetic_single_byte_mutation_cases':len(mutations),'unified_fetch_hazard_cases':len(bad),'isolated_fetch_hazard_cases':0,
            'model_following_existing_control_flow_only':True,'physical_fetch_mapping_qualified':False}


def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('helpers',type=Path);args=p.parse_args()
    sys.path.insert(0,str(args.helpers.resolve()))
    import chr_r08_kaico_cfg as c
    from chr_r07_kaico_static import ARCHIVE_SHA,OS_SHA
    for name,expected in [('chr_r07_kaico_static.py','34561e56565d34c5cb30721948e26c228b38bdbe'),('chr_r08_kaico_cfg.py','292aad53a7954515574c2e275bad255635232e5c'),('Opcodes.json','6d5e4f309252ce6fa6b0716738ffdd5a1501747d')]:
        assert c.gitblob((args.helpers/name).read_bytes())==expected
    assert sha256(args.archive.read_bytes()).hexdigest()==ARCHIVE_SHA
    with ZipFile(args.archive) as z:b=z.read('EDGB/GBOS.GB')
    assert len(b)==32768 and sha256(b).hexdigest()==OS_SHA
    table=json.loads((args.helpers/'Opcodes.json').read_text())['unprefixed'];lens=[table[f'0x{i:02X}']['bytes'] for i in range(256)];lens[203]=2;c.tests(lens)
    seen,con,*_=c.walk(b,lens);assert len(seen)==19057 and not con
    # The two copy routines and separate reset stub have straight-line/block-loop shapes.
    recovery,conflicts,*_=c.walk(b,lens,root=0x790);assert not conflicts
    def expect(pc,op,arg=None,allowed=seen):
        assert pc in allowed and b[pc]==op,f'{pc:04X}'
        if arg is not None:assert int.from_bytes(b[pc+1:pc+lens[op]],'little')==arg,f'{pc:04X}'
    def branch(pc,op,target,allowed=seen):
        expect(pc,op,allowed=allowed);n=lens[op]
        dst=pc+n+int.from_bytes(b[pc+1:pc+n],'little',signed=True) if op in c.JR else int.from_bytes(b[pc+1:pc+n],'little')
        assert dst==target,f'{pc:04X}'
    # Own-ROM startup stage: full 32768 CPU address bytes into disjoint numbered windows.
    expect(0x28f,0xfa,0x200);expect(0x292,0xfe,0xa5);branch(0x294,0xc4,0x2ca)
    expect(0x2d4,0x06,0x18);expect(0x2d6,0x21,0x0000);expect(0x2e2,0x04);expect(0x2e3,0x11,0xa000)
    for pc,op in [(0x2e6,0x2a),(0x2e7,0x12),(0x2e8,0x13),(0x2e9,0x7a)]:expect(pc,op)
    expect(0x2ea,0xfe,0xb0);branch(0x2ec,0x20,0x2e6);expect(0x2ef,0xfe,0x20);branch(0x2f1,0x20,0x2de)
    expect(0x2ff,0xea,0x200);expect(0x303,0xea,0x212)
    expect(0x29f,0x21,0x216);expect(0x2a2,0x11,0xa216);expect(0x2a5,0x0e,8);expect(0x2ab,0x0c)
    for pc,op in [(0x2ac,0x1a),(0x2ad,0x22),(0x2ae,0x1c),(0x2b1,0x14),(0x2b2,0x7a),(0x2ba,0x79)]:expect(pc,op)
    branch(0x2af,0x20,0x2ac);expect(0x2b3,0xfe,0xb0);branch(0x2b5,0x20,0x2ac);expect(0x2b7,0x11,0xa000);expect(0x2bb,0xfe,0x10);branch(0x2bd,0x20,0x2a7)
    expect(0x2c1,0xea,0x201);expect(0x2c4,0x31,0xdff0);branch(0x2c7,0xc3,0x8e5)
    # Startup after overlay marker can patch two absolute operands in copy code itself.
    expect(0x499e,0x11,0x2a1);expect(0x49a2,0xd6,8);branch(0x49a4,0x20,0x49bc)
    expect(0x49a6,0x21,0x2a0);expect(0x49a9,0x36,0x16);expect(0x49ab,0x2e,0xa1);expect(0x49ad,0x36,2)
    expect(0x49af,0x2e,0xa3);expect(0x49b1,0x36,0x16);expect(0x49b3,0x2e,0xa4);expect(0x49b5,0x36,0xa2);branch(0x49b7,0xcd,0x267)
    # Explicit marker clearing route enters copied WRAM flash-shaped routine, not safe reset.
    branch(0x26a,0xc3,0x767);branch(0x48a4,0xcd,0x26a)
    expect(0x767,0x3e,0);expect(0x769,0xea,0x200);expect(0x76c,0xea,0x201);expect(0x76f,0xea,0x212)
    expect(0x782,0x21,0x790);expect(0x785,0x11,0xc000)
    for pc,op in [(0x788,0x2a),(0x789,0x12),(0x78a,0x1c)]:expect(pc,op)
    branch(0x78b,0x20,0x788);branch(0x78d,0xc3,0xc000)
    # Confirm erase-shaped absolute writes and 32 KiB program-shaped loop, without
    # exposing command operands or proposing any flash procedure.
    for pc,op in [(0x7b2,0xea),(0x7b5,0xea),(0x7b8,0xea),(0x7bb,0xea),(0x7de,0x70),(0x7e6,0x2c),(0x7e9,0x24)]:expect(pc,op,allowed=recovery)
    expect(0x7c5,0x21,0,allowed=recovery);expect(0x7eb,0xfe,0x80,allowed=recovery)
    branch(0x7e4,0x30,0x7df,recovery);branch(0x7e7,0x20,0x7c8,recovery);branch(0x7ed,0x20,0x7c8,recovery);branch(0x7f4,0xc3,0x100,recovery)
    er,cc,*_=c.walk(b,lens,root=0x515);rd,rc,*_=c.walk(b,lens,root=0xe5f);st,sc,*_=c.walk(b,lens,root=0x2ca)
    assert not cc and not rc and not sc and len(st)==30 and len(er)==61 and len(rd)==416
    assert 0x767 not in st and 0x1055 not in rd and 0x515 not in rd
    explicit_markers={f'{addr:04X}':[f'{pc:04X}' for pc in sorted(seen) if b[pc]==0xea and int.from_bytes(b[pc+1:pc+3],'little')==addr] for addr in [0x200,0x201]}
    assert explicit_markers=={'0200':['02FF','0769'],'0201':['02C1','076C']}
    receipt={'archive_sha256':ARCHIVE_SHA,'vendor_rom_sha256':OS_SHA,'aligned_start_count':len(seen),
        'own_rom_stage':{'source_cpu_range':'0000..7FFF','logical_stage_bank_range':'18..1F','bytes':32768,'static_instruction_starts':len(st)},
        'sd_overlay_stage':{'logical_stage_bank_range':'08..0F','bytes':32768,'disjoint_logical_bank_sets':True},
        'activation':synthetic_fetch_trace(lens,b),'explicit_marker_store_sites':explicit_markers,
        'conditional_reentry_operand_patch':{'first_code_offset':'49A6','patched_operand_addresses':['02A0','02A1','02A3','02A4'],'activation_recalled':True},
        'marker_clear_route':{'source':'026A->0767','trampoline_source_rom':'0790','trampoline_copy_bytes':256,'target_cpu':'C000','erase_shaped_absolute_stores':4,'program_shaped_loop_bytes':32768,'terminal_jump':'0100','safe_reset_qualified':False},
        'ordinary_read_static_count':len(rd),'explicit_erase_root_static_count':len(er),
        'read_root_does_not_reach_known_erase_or_sd_write_roots':True,'physical_staging_storage_type_proven':False,'power_cycle_restoration_proven':False,'device_actions':0}
    print(json.dumps(receipt,indent=2,sort_keys=True))
if __name__=='__main__':main()
