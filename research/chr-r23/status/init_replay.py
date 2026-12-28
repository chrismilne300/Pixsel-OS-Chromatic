#!/usr/bin/env python3
"""Read-only fixture of 0BD2 startup and first dummy clock failure guard.
Usage: python init_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR
No full initialization coverage. No output image or physical access.
"""
import sys
sys.path.insert(0,sys.argv[3])
from r22_repair_replay import *

def trial(patched,case,flag,cursor,cmd_status,ready_fail=False):
    g=init(alloc(),2)
    pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
    blank=c.create_string_buffer(bytes(32768));load(g,blank,32768)
    boot=bytearray(256);boot[:4]=H('F3 C3 FC 00');boot[252:]=H('3E 01 E0 50')
    bootbuf=c.create_string_buffer(bytes(boot));bootload(g,bootbuf,256);turbo(g,True,True)
    r=reg(g).contents
    for _ in range(20):
        if r.pc==0x100:break
        run(g)
    assert r.pc==0x100
    sp=0xcfe0
    write(g,sp,0);write(g,sp+1,0xc1)
    for i,v in enumerate(cursor.to_bytes(4,'little')):write(g,0xc001+i,v)
    write(g,0xc005,0x5a)
    r.sp=sp;r.pc=0xbd2;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
    fixture=dict(code)
    for lo,hi in [(0xbd2,0xc1b),(0xe1f,0xe22),(0x21f,0x222),(0x225,0x228),(0x228,0x22b),(0x3ce,0x3f5)]:
        fixture.update((a,rom[a]) for a in range(lo,hi))
    fixture.update({0x203:flag,0xb0f:0x1e,0xb10:cmd_status,0xb11:0xc9,0xc1b:0})
    if patched:
        # Both init stop calls share a normalized status and abort guard.
        for pc in (0xbed,0xc02):
            assert rom[pc:pc+3]==H('CD DD 0F')
            fixture.update((pc+i,v) for i,v in enumerate(H('CD D0 70')))
        fixture.update((0x70d0+i,v) for i,v in enumerate(H('CD A0 70 C8 21 05 C0 36 00 E1 C3 1F 0E')))
        # First 32 dummy-clock loop: remove arg and saved BC without touching carry,
        # branch existing init epilogue on carry set. Original INC BC on success.
        assert rom[0xc10:0xc13]==H('33 C1 03')
        fixture.update((0xc10+i,v) for i,v in enumerate(H('C3 E0 70')))
        fixture.update((0x70e0+i,v) for i,v in enumerate(H('33 C1 DA 1F 0E 03 C3 13 0C')))
    status_reads=0;data_reads=0;blocked=[];unexpected=[];pcs=Counter();clocks=0
    @RT
    def rd(_g,a,v):
        nonlocal status_reads,data_reads
        if a in fixture:return fixture[a]
        if a==0xbf00:
            status_reads+=1
            return 0 if ready_fail and clocks==1 else 0x40
        if a==0xbe00:data_reads+=1;return 0xff
        if a<0x8000 or 0xa000<=a<0xc000:
            unexpected.append(a);return 0
        return v
    @WT
    def wr(_g,a,v):
        nonlocal clocks
        if 0xc000<=a<0xe000:return True
        if a==0xbe00:clocks+=1
        blocked.append((a,v));return False
    read_cb(g,rd);write_cb(g,wr)
    for step in range(1,800000):
        if r.pc in (0xc100,0xc1b):break
        assert r.pc in fixture,(case,hex(r.pc),step)
        pcs[r.pc]+=1;run(g)
    assert not unexpected and r.pc in (0xc100,0xc1b)
    read=fn('GB_read_memory',U8,P,U16)
    result=dict(patched=patched,case=case,e=r.de&255,exit_pc=f'{r.pc:04X}',balanced=r.sp==sp+2 if r.pc==0xc100 else None,c005=read(g,0xc005),cursor=int.from_bytes(bytes(read(g,0xc001+i) for i in range(4)),'little'),stop_cmd_calls=pcs[0xb0f],clock_writes_blocked=clocks,ready_status_reads=status_reads,data_reads=data_reads,effective_cart_writes=0,blocked_cart_writes=len(blocked))
    if case=='reinit-stop-error':
        assert result['e']==(0xd3 if patched else 0) and result['c005']==(0 if patched else 1)
        assert result['balanced'] and result['cursor']==0xffffffff and result['stop_cmd_calls']==1 and clocks==0
    elif case=='reinit-stop-ok':
        assert result['e']==0 and result['c005']==1 and result['balanced'] and result['cursor']==0xffffffff and result['stop_cmd_calls']==1 and clocks==0
    elif case=='fresh-stop-error':
        assert result['c005']==0 and result['cursor']==0xffffffff and result['stop_cmd_calls']==1
        assert (result['e']==0xd3 and result['balanced'] and clocks==0) if patched else (r.pc==0xc1b and clocks==32 and data_reads==32)
    elif case=='fresh-first-clock-timeout':
        assert result['c005']==0 and result['cursor']==0xffffffff and result['stop_cmd_calls']==0
        assert (result['e']==0xd3 and result['balanced'] and clocks==1 and data_reads==0 and status_reads==65536) if patched else (r.pc==0xc1b and clocks==32 and data_reads==31 and status_reads==65536+31)
    elif case=='fresh-clocks-ok':
        assert r.pc==0xc1b and clocks==32 and data_reads==32 and status_reads==32
    assert all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked),blocked
    free(g);dealloc(g);return result

if __name__=='__main__':
    results=[]
    for fixed in (False,True):
        for case,flag,cursor,cmd,fail in [
          ('reinit-stop-error',1,42,0xd3,False),
          ('reinit-stop-ok',1,42,0,False),
          ('fresh-stop-error',255,42,0xd3,False),
          ('fresh-first-clock-timeout',255,0xffffffff,0,True),
          ('fresh-clocks-ok',255,0xffffffff,0,False),
        ]:
            result=trial(fixed,case,flag,cursor,cmd,fail);results.append(result);print(result,file=sys.stderr)
    print(json.dumps(dict(archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),r22_repair_source_sha256=sha((Path(sys.argv[3])/'r22_repair_replay.py').read_bytes()),hardware_access=False,complete_initialization_verified=False,effective_cart_writes=0,trials=results),indent=2))
