#!/usr/bin/env python3
"""R23 read/stop caller + actual R25 fast command, R22 copy/stop repair.
Inert SameBoy only, scripted register values, no cartridge or ROM output.
Uses same R23 fixture guards; placement not qualified.
"""
from fast_command_replay import *

def composed(case,current,lba,count,scripts,data,want_e,want_cur,want_commands,want_writes):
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
    args=(0xc100,lba & 65535,lba>>16,0xc400,count)
    for i,w in enumerate(args):
        write(g,sp+2*i,w&255);write(g,sp+2*i+1,w>>8)
    for i in range(1024):write(g,0xc400+i,0x5a)
    for i,v in enumerate(current.to_bytes(4,'little')):write(g,0xc001+i,v)
    r.sp=sp;r.pc=0xe5f;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
    fixture=dict(code)
    for lo,hi in [(0xe22,0xf1e),(0x219,0x228),(0x22b,0x22e),(0x3ce,0x3f5)]:
        fixture.update((a,rom[a]) for a in range(lo,hi))
    fixture[0x203]=1 # SDHC mode fixture
    fixture.update((0x0b0f+i,v) for i,v in enumerate(tail))
    # Exact R23 caller guards previously tested in isolation.
    assert rom[0xe88:0xe8b]==H('CD DD 0F') and rom[0xf16:0xf19]==H('CD 25 02')
    fixture.update((0xe88+i,v) for i,v in enumerate(H('CD B0 70')))
    fixture.update((0x70b0+i,v) for i,v in enumerate(H('CD A0 70 C8 E1 C1 C3 1B 0F')))
    fixture.update((0xf16+i,v) for i,v in enumerate(H('CD C0 70')))
    fixture.update((0x70c0+i,v) for i,v in enumerate(H('CD 25 02 C3 09 10')))
    reads=0;commands=[];active=None;blocked=[];unexpected=[];payload_writes=[];pcs=Counter()
    read=fn('GB_read_memory',U8,P,U16)
    @RT
    def rd(_g,a,v):
        nonlocal reads
        if a in fixture:return fixture[a]
        if a==0xbf00:
            if active is None:
                unexpected.append(('status outside command',a));return 0
            assert active['tx'];active['last_status_reads']+=1;active['status_reads']+=1
            return 0 if active['fail_tx']==len(active['tx']) else 0x40
        if a==0xbe00:
            if active is not None:
                active['rx']+=1
                assert len(active['tx'])>=9
                return active['response']
            reads+=1;return data[reads-1] if reads<=len(data) else 0xff
        if a<0x8000 or 0xa000<=a<0xc000:
            unexpected.append(a);return 0
        return v
    @WT
    def wr(_g,a,v):
        if 0xc000<=a<0xe000:
            if 0xc400<=a<0xc800:payload_writes.append((a,v))
            return True
        blocked.append((a,v))
        if a==0xbe00:
            assert active is not None,(case,'unexpected data write',hex(r.pc))
            active['tx'].append(v);active['last_status_reads']=0
        return False
    read_cb(g,rd);write_cb(g,wr)
    for step in range(1,1000000):
        if r.pc==0xc100:break
        if active is not None and r.pc==active['return_pc']:
            active['e']=r.de&255;active['carry']=bool(r.af&0x10);active=None
        if r.pc==0xb0f:
            assert active is None and len(commands)<len(scripts)
            command=read(g,r.sp+2)
            argument=int.from_bytes(bytes(read(g,r.sp+3+i) for i in range(4)),'little')
            assert command in (0x4c,0x52)
            response,fail_tx=scripts[len(commands)]
            active=dict(command=f'{command:02X}',argument=argument,response=response,fail_tx=fail_tx,return_pc=read(g,r.sp)|(read(g,r.sp+1)<<8),tx=[],rx=0,status_reads=0,last_status_reads=0)
            commands.append(active)
        assert r.pc in fixture,(case,hex(r.pc),step)
        pcs[r.pc]+=1;run(g)
    assert not unexpected and r.pc==0xc100 and r.sp==sp+2 and active is None,(case,unexpected,hex(r.pc),step)
    final_cur=int.from_bytes(bytes(read(g,0xc001+i) for i in range(4)),'little')
    assert r.de&255==want_e and final_cur==want_cur and [e['command'] for e in commands]==want_commands and len(payload_writes)==want_writes,(case,r.de&255,hex(final_cur),commands,len(payload_writes))
    for e in commands:
        expected=bytes([255,int(e['command'],16)])+e['argument'].to_bytes(4,'big')+bytes([255]*3)
        assert bytes(e['tx'])==expected[:len(e['tx'])]
        if e['fail_tx']:
            assert len(e['tx'])==e['fail_tx'] and e['last_status_reads']==65536 and e['e']==255 and e['carry']
        else:
            assert len(e['tx'])==9 and e['rx']==1 and e['e']==e['response'] and not e['carry']
        e['tx']=bytes(e['tx']).hex()
    payload=list(range(256))*2
    payload_sha=sha(bytes(read(g,0xc400+i) for i in range(1024)))
    assert payload_sha==sha(bytes(payload*(want_writes//512)+[0x5a]*(1024-want_writes)))
    assert all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked)
    result=dict(case=case,initial_cursor=f'{current:08X}',lba=f'{lba:08X}',count=count,e=r.de&255,final_cursor=f'{final_cur:08X}',commands=commands,stack_balanced=True,steps=step-1,token_data_reads=reads,payload_writes=len(payload_writes),payload_sha256=payload_sha,blocked_cart_writes=len(blocked),effective_cart_writes=0)
    free(g);dealloc(g);return result

if __name__=='__main__':
    payload=[255,254]+list(range(256))*2+[255]
    cases=[
        ('inactive-start-ok',0xffffffff,42,1,[(0,0)],payload,0,43,['52'],512),
        ('active-stop-ok',41,42,1,[(0,0),(0,0)],payload,0,43,['4C','52'],512),
        ('active-stop-raw-error',41,42,1,[(0xd3,0)],[],0xd3,0xffffffff,['4C'],0),
        ('active-stop-tx-timeout',41,42,1,[(0,1)],[],0xff,0xffffffff,['4C'],0),
        ('active-stop-rx-timeout',41,42,1,[(0,9)],[],0xff,0xffffffff,['4C'],0),
        ('inactive-start-error',0xffffffff,42,1,[(1,0)],[],0xd2,0xffffffff,['52'],0),
        ('active-start-tx-timeout',41,42,1,[(0,0),(0,3)],[],0xd2,0xffffffff,['4C','52'],0),
        ('inactive-start-rx-timeout',0xffffffff,42,1,[(0,9)],[],0xd2,0xffffffff,['52'],0),
        ('sequential-copy-ok',42,42,1,[],payload,0,43,[],512),
        ('sequential-copy-timeout',42,42,1,[],[],0xd3,0xffffffff,[],0),
        ('new-copy-timeout',0xffffffff,42,1,[(0,0)],[],0xd3,0xffffffff,['52'],0),
        ('wide-lba',0xffff,0x12ffffff,1,[(0,0),(0,0)],payload,0,0x13000000,['4C','52'],512),
    ]
    results=[]
    for case in cases:
        result=composed(*case);results.append(result);print(result['case'],file=sys.stderr)
    print(json.dumps(dict(archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),r22_source_sha256=sha((Path(sys.argv[3])/'r22_repair_replay.py').read_bytes()),hardware_access=False,physical_reset_verified=False,effective_cart_writes=0,fixture_only=True,trials=results),indent=2))
