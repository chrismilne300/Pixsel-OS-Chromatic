#!/usr/bin/env python3
"""Read-only fixture; exact archived 0E5F caller + R22 lower repairs.
Usage: python caller_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR
No image output, no physical cartridge I/O. Command responses scripted.
"""
import sys
sys.path.insert(0,sys.argv[3])
from r22_repair_replay import *

def trial(patched, case, current, lba, count, cmds, data, want_e, want_cur, want_cmds, want_writes):
    g=init(alloc(),2)
    pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
    blank=c.create_string_buffer(bytes(32768));load(g,blank,32768)
    boot=bytearray(256);boot[:4]=H('F3 C3 FC 00');boot[252:]=H('3E 01 E0 50')
    bootbuf=c.create_string_buffer(bytes(boot))
    bootload(g,bootbuf,256);turbo(g,True,True)
    r=reg(g).contents
    for _ in range(20):
        if r.pc==0x100:break
        run(g)
    assert r.pc==0x100
    sp=0xcfe0
    args=(0xc100,lba & 65535,lba>>16,0xc400,count)
    for i,w in enumerate(args):
        write(g,sp+2*i,w&255);write(g,sp+2*i+1,w>>8)
    for i in range(1024):write(g,0xc400+i,0x5a)
    for i,v in enumerate(current.to_bytes(4,'little')):write(g,0xc001+i,v)
    r.sp=sp;r.pc=0xe5f;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
    fixture=dict(code)
    for lo,hi in [(0xe22,0xf1e),(0x225,0x228),(0x222,0x225),(0x22b,0x22e),(0x3ce,0x3f5)]:
        fixture.update((a,rom[a]) for a in range(lo,hi))
    # Archived SDHC flag and command transport stub.
    fixture.update({0x203:1,0xb0f:0x1e,0xb11:0xc9})
    if patched:
        # Same call site: guard exits through original cleanup of 4 locals.
        assert rom[0xe88:0xe8b]==H('CD DD 0F')
        assert rom[0xf16:0xf19]==H('CD 25 02')
        fixture.update((0xe88+i,v) for i,v in enumerate(H('CD B0 70')))
        fixture.update((0x70b0+i,v) for i,v in enumerate(H('CD A0 70 C8 E1 C1 C3 1B 0F')))
        fixture.update((0xf16+i,v) for i,v in enumerate(H('CD C0 70')))
        fixture.update((0x70c0+i,v) for i,v in enumerate(H('CD 25 02 C3 09 10')))
    reads=0;calls=[];blocked=[];unexpected=[];pcs=Counter();payload_writes=[]
    read=fn('GB_read_memory',U8,P,U16)
    @RT
    def rd(_g,a,v):
        nonlocal reads
        if a==0xb10:
            if len(calls)>=len(cmds):unexpected.append(a);return 0xe8
            # Stub status read; obtain command byte using SP and WRAM read only.
            cmd=read(g,r.sp+2)
            calls.append((cmd,cmds[len(calls)]));return calls[-1][1]
        if a in fixture:return fixture[a]
        if a==0xbe00:
            reads+=1;return data[reads-1] if reads<=len(data) else 0xff
        if a<0x8000 or 0xa000<=a<0xc000:
            unexpected.append(a);return 0
        return v
    @WT
    def wr(_g,a,v):
        if 0xc000<=a<0xe000:
            if 0xc400<=a<0xc800:payload_writes.append((a,v))
            return True
        blocked.append((a,v));return False
    read_cb(g,rd);write_cb(g,wr)
    for step in range(1,700000):
        if r.pc==0xc100:break
        assert r.pc in fixture,(case,hex(r.pc),step)
        pcs[r.pc]+=1;run(g)
    assert not unexpected and r.pc==0xc100,(case,unexpected,hex(r.pc),step)
    final_cur=int.from_bytes(bytes(read(g,0xc001+i) for i in range(4)),'little')
    result=dict(patched=patched,case=case,initial_cursor=f'{current:08X}',lba=f'{lba:08X}',count=count,e=r.de&255,final_cursor=f'{final_cur:08X}',commands=[f'{cmd:02X}' for cmd,st in calls],command_status=[st for cmd,st in calls],stack_balanced=r.sp==sp+2,steps=step-1,token_data_reads=reads,payload_writes=len(payload_writes),payload_sha256=sha(bytes(read(g,0xc400+i) for i in range(1024))),blocked_cart_writes=len(blocked),effective_cart_writes=0)
    assert result['stack_balanced'],result
    assert result['e']==want_e and final_cur==want_cur and result['commands']==want_cmds and len(payload_writes)==want_writes,result
    payload=list(range(256))*2
    assert result['payload_sha256']==sha(bytes(payload*(want_writes//512)+[0x5a]*(1024-want_writes))),result
    assert all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked),blocked
    free(g);dealloc(g);return result

if __name__=='__main__':
    data=[255,254]+list(range(256))*2+[255]
    results=[]
    for fixed in [False,True]:
        cases=[
          ('inactive-start-ok',0xffffffff,42,1,[0],data,0,43,['52'],512),
          ('active-stop-ok',41,42,1,[0,0],data,0,43,['4C','52'],512),
          ('active-stop-error',41,42,1,[0xd3] if fixed else [0xd3,0],data,0xd3 if fixed else 0,0xffffffff if fixed else 43,['4C'] if fixed else ['4C','52'],0 if fixed else 512),
          ('inactive-start-error',0xffffffff,42,1,[1],[],0xd2,0xffffffff,['52'],0),
          ('active-start-error',41,42,1,[0,1],[],0xd2,0xffffffff,['4C','52'],0),
          ('sequential-copy-ok',42,42,1,[],data,0,43,[],512),
          ('sequential-copy-timeout',42,42,1,[],[],0xd3,0xffffffff if fixed else 43,[],0),
          ('new-copy-timeout',0xffffffff,42,1,[0],[],0xd3,0xffffffff if fixed else 43,['52'],0),
          ('wide-lba',0xffff,0x12ffffff,1,[0,0],data,0,0x13000000,['4C','52'],512),
        ]
        for case in cases:
            result=trial(fixed,*case);results.append(result);print(result['patched'],result['case'],file=sys.stderr)
    print(json.dumps(dict(archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),r22_repair_source_sha256=sha((Path(sys.argv[3])/'r22_repair_replay.py').read_bytes()),hardware_access=False,physical_reset_verified=False,effective_cart_writes=0,trials=results),indent=2))
