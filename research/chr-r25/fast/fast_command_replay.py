#!/usr/bin/env python3
"""Owner archive and exact SameBoy fixture only. No new ROM or device access.
0B0F is a separate fast read/stop command family; preserve write-only vs read phases.
Candidate uses bounded readiness from R22, whose actual applicability to fast
hardware registers remains unverified. Never send CMD25 in this harness.
"""
import sys
sys.path.insert(0,sys.argv[3])
from r22_repair_replay import *
from full_command_replay import A

def compact_fast():
    q=A(0x0b0f)
    q.e('E8FDCD2202') # original 3 locals, begin mode
    q.e('3EFF');q.call('tx');q.jr('38','failure')
    q.e('F8057E');q.call('tx');q.jr('38','failure')
    q.e('F8090604') # most significant byte first: SP+9 is original argument high byte
    q.label('arg');q.e('3A');q.call('tx');q.jr('38','failure')
    q.e('05');q.jr('20','arg')
    for _ in range(2):
        q.e('3EFF');q.call('tx');q.jr('38','failure')
    q.e('3EFF');q.call('rx');q.jr('38','failure')
    q.e('010108')
    q.label('poll');q.e('7B3C');q.jr('20','success')
    q.e('3EFF');q.call('rx');q.jr('38','failure')
    q.e('0B78B1');q.jr('20','poll')
    q.label('success');q.e('CD2502E803B7C9')
    q.label('failure');q.e('CD25021EFFE80337C9')
    q.label('tx');q.e('EA00BEC3F503') # write, wait only; deliberately no receive
    q.label('rx');q.call('tx');q.e('D8FA00BE5FC9')
    out=q.finish();assert len(out)<=0x0bd2-0x0b0f
    return out,q.l
tail,labels=compact_fast()

def trial(compact,case,cmd,arg,response,polls=0,fail_tx=0,ready_at=1):
    assert cmd in (0x52,0x4c)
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
    for i,v in enumerate(H('00C1')+bytes([cmd])+arg.to_bytes(4,'little')):write(g,sp+i,v)
    r.sp=sp;r.pc=0x0b0f;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
    fixture=dict(code)
    for lo,hi in [(0x0b0f,0x0bd2),(0x219,0x228),(0x3bc,0x3f5)]:
        fixture.update((a,rom[a]) for a in range(lo,hi))
    if compact:
        for a_ in range(0x0b0f,0x0bd2):fixture.pop(a_)
        fixture.update((0x0b0f+i,v) for i,v in enumerate(tail))
    tx=[];rx=[];blocked=[];unexpected=[];pcs=Counter();per_tx_status=[];per_tx_data=[]
    @RT
    def rd(_g,a,v):
        if a in fixture:return fixture[a]
        if a==0xbf00:
            assert tx
            per_tx_status[-1]+=1
            return 0 if (fail_tx==len(tx) or per_tx_status[-1]<ready_at) else 0x40
        if a==0xbe00:
            assert tx;per_tx_data[-1]+=1
            val=response if len(tx)>=9+polls else 255
            rx.append(val);return val
        if a<0x8000 or 0xa000<=a<0xc000:
            unexpected.append(a);return 0
        return v
    @WT
    def wr(_g,a,v):
        if 0xc000<=a<0xe000:return True
        blocked.append((a,v))
        if a==0xbe00:
            tx.append(v);per_tx_status.append(0);per_tx_data.append(0)
        return False
    read_cb(g,rd);write_cb(g,wr)
    for step in range(1,2000000):
        if r.pc==0xc100:break
        assert r.pc in fixture,(compact,case,hex(r.pc),step)
        pcs[r.pc]+=1;run(g)
    assert not unexpected and r.pc==0xc100 and r.sp==sp+2,(case,unexpected,hex(r.pc),hex(r.sp))
    expected=bytes([255,cmd])+arg.to_bytes(4,'big')+bytes([255,255,255])
    assert bytes(tx[:min(9,len(tx))])==expected[:len(tx)],(case,bytes(tx[:9]).hex(),expected.hex())
    assert all(v==255 for v in tx[9:])
    assert pcs[0x222]==1 and pcs[0x225]==1
    if not fail_tx or not compact:
        n=9+min(polls,2049)
        assert len(tx)==n and len(rx)==n-8 and (r.de&255)==(response if polls<=2049 else 255),(case,len(tx),len(rx),r.de&255,n)
        assert per_tx_data==[0]*8+[1]*(n-8)
        assert per_tx_status==([ready_at]*n if compact else [0]*n)
        if compact:assert not r.af&0x10
    else:
        assert len(tx)==fail_tx and len(rx)==max(0,fail_tx-9)
        assert per_tx_status[-1]==65536 and per_tx_data[-1]==0
        assert (r.de&255)==255 and r.af&0x10
    assert all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked)
    result=dict(compact=compact,case=case,cmd=f'{cmd:02X}',argument=f'{arg:08X}',e=r.de&255,carry=bool(r.af&0x10),tx_count=len(tx),tx_prefix=bytes(tx[:9]).hex(),rx_count=len(rx),poll_status_count=sum(per_tx_status),timeout_tx=fail_tx,mode_begin_calls=pcs[0x222],mode_end_calls=pcs[0x225],stack_balanced=True,blocked_cart_writes=len(blocked),effective_cart_writes=0)
    free(g);dealloc(g);return result

if __name__=='__main__':
    cases=[('read',0x52,0x12345678,0,0,0,1),('stop',0x4c,0,0,0,0,1),('raw-D3',0x52,0x12345678,0xd3,0,0,1),('delayed-response',0x52,0x12345678,0,17,0,1),('poll-limit-success',0x52,0x12345678,0,2049,0,1),('poll-limit-none',0x52,0x12345678,0,2050,0,1),('ready-late',0x52,42,0,0,0,17)]
    cases += [(f'timeout-{n}',0x52,0x12345678,0,1 if n==10 else 0,n,1) for n in range(1,11)]
    results=[]
    for fixed in (False,True):
        for case,cmd,arg,response,polls,fail,ready in cases:
            result=trial(fixed,case,cmd,arg,response,polls,fail,ready);results.append(result);print(fixed,case,result['tx_count'],file=sys.stderr)
    print(json.dumps(dict(owner_archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),r22_source_sha256=sha((Path(sys.argv[3])/'r22_repair_replay.py').read_bytes()),original_command_bytes=0x0bd2-0x0b0f,compact_command_bytes=len(tail),local_bytes_reclaimed=0x0bd2-0x0b0f-len(tail),command_start='0B0F',command_end=f'{0x0b0f+len(tail)-1:04X}',hardware_access=False,effective_cart_writes=0,fixture_only=True,trials=results),indent=2))
