#!/usr/bin/env python3
"""Offline-only integrated 0975 caller and remaining init-byte postlude qualification.
Uses original archive + R22 bounded byte wrapper + R24 compact command in CPU fixture.
No deployable ROM, physical IO, or full startup claimed.
Usage: python guard_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR R24_SD_DIR
"""
import sys
sys.path.insert(0,sys.argv[4])
from full_command_replay import *
from pathlib import Path

# Each observed 0975 call has CALL followed by compiler stack cleanup.
# Keep the call and argument pushes intact. Guard immediately while carry survives.
SITES=[(0x0c3a,False),(0x0c91,True),(0x0cb6,True),(0x0cf7,False),(0x0d49,False),(0x0d66,False),(0x0d96,True),(0x0dbb,True),(0x0de2,True)]
RETRY=0x10ce
BYTE_SITES=[(0x0c4a,True,False),(0x0d0f,False,True),(0x0d1e,True,True)]
# Addresses 0x7100+ are synthetic fixture addresses only; not mapped hardware.
def guards():
    d={}
    def put(addr,b):d.update((addr+i,v) for i,v in enumerate(b))
    def call(addr):return H('CD')+addr.to_bytes(2,'little')
    def jp(addr):return H('C3')+addr.to_bytes(2,'little')
    # Shared 0975 postludes. Pop helper return, free 5 args, restore optional saved BC.
    # Carry must be evaluated FIRST (ADD SP,5 destroys it); success publishes local E.
    # LD HL,SP+2 points at original local after pushing helper return. SCF;CCF clears H/C,
    # restoring exact flags from the original LD HL,SP+0. Original E kept even raw D3.
    for saved,addr in [(False,0x7100),(True,0x7120)]:
        p=H('E1')+H('E805')+(H('C1') if saved else b'')
        success=p+H('E5F80273373FC9')
        failure=p+H('1ED3')+jp(0x0e1f)
        put(addr,H('38')+bytes([len(success)])+success+failure)
    for site,saved in SITES:
        post=site+3
        stock=H('E805')+(H('C1') if saved else b'')+H('F80073')
        assert rom[post:post+len(stock)]==stock
        put(post,call(0x7120 if saved else 0x7100)+bytes(len(stock)-3))
    # 1096 has one local byte; 10CE prior retry would lose CF and loop again.
    post=RETRY+3
    assert rom[post:post+4]==H('E80518D8')
    put(post,jp(0x7140)+H('00'))
    target=post+4-40
    success=H('E805')+jp(target)
    failure=H('E8051ED333C9') # remove args and 1096 local, return to init caller
    put(0x7140,H('38')+bytes([len(success)])+success+failure)
    # Direct remaining 021F clocks: check carry after INC SP/POP BC (neither sets flags).
    # Last two occur after explicit mode begin; failure closes that mode once.
    for (site,saved,active),addr in zip(BYTE_SITES,[0x7150,0x7170,0x7190]):
        post=site+3
        stock=H('33C103') if saved else H('33F80073')
        assert rom[post:post+len(stock)]==stock
        put(post,jp(addr)+bytes(len(stock)-3))
        success=(H('03') if saved else H('F80073'))+jp(post+len(stock))
        failure=(call(0x225) if active else b'')+H('1ED3')+jp(0x0e1f)
        put(addr,(H('33C1') if saved else H('33'))+H('38')+bytes([len(success)])+success+failure)
    return d
guard=guards()

def trial(patched,site,kind,case,response=0,timeout=False,local_sp=0xcfe0):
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
    if kind=='command':
        saved=dict(SITES)[site]
        args=H('48AA010000') # packet 48 000001AA, deliberately same for all 9 stack contexts
        stock=H('E805')+(H('C1') if saved else b'')+H('F80073')
        next_pc=site+3+len(stock)
    elif kind=='retry':
        saved=False;args=H('4000000000');next_pc=site+3+4-40
    else:
        saved,active={a:(b,c) for a,b,c in BYTE_SITES}[site]
        args=H('FF');next_pc=site+3+(3 if saved else 4)
    # Model exact caller stack layout immediately before CALL; canary local and return.
    local=bytes([0xa5]) if kind=='retry' else bytes([0xa5,0x66,0x77])
    for i,v in enumerate(local+H('00C1')):write(g,local_sp+i,v)
    words=args+(H('3412') if saved else b'')
    sp=local_sp-len(words)
    for i,v in enumerate(words):write(g,sp+i,v)
    # Keep card state sentinel inactive for init fixture, e.g. already reset.
    write(g,0xc005,0); 
    for i in range(4):write(g,0xc001+i,255)
    r.sp=sp;r.pc=site;r.bc=0xbeef;r.de=0xbe78;r.hl=0x9abc;r.af=0
    fixture=dict(code)
    for lo,hi in [(0xbd2,0xe22),(0x1096,0x10e1),(0x91d,0x975),(0x21f,0x228),(0x3ce,0x3f5)]:
        fixture.update((a,rom[a]) for a in range(lo,hi))
    fixture.update((0x0975+i,v) for i,v in enumerate(tail))
    if patched:fixture.update(guard)
    tx=[];blocked=[];unexpected=[];pcs=Counter();per_tx_status=[];replies=[]
    @RT
    def rd(_g,a,v):
        if a in fixture:return fixture[a]
        if a==0xbf00:
            assert tx
            per_tx_status[-1]+=1
            return 0 if timeout and len(tx)==timeout else 0x40
        if a==0xbe00:
            assert tx
            val=response if kind=='byte' or len(tx)>=9 else 255
            replies.append(val);return val
        if a<0x8000 or 0xa000<=a<0xc000:
            unexpected.append(a);return 0
        return v
    @WT
    def wr(_g,a,v):
        if 0xc000<=a<0xe000:return True
        blocked.append((a,v))
        if a==0xbe00:tx.append(v);per_tx_status.append(0)
        return False
    read_cb(g,rd);write_cb(g,wr)
    for step in range(1,800000):
        if r.pc in (next_pc,0xc100):break
        assert r.pc in fixture,(case,hex(site),hex(r.pc),step)
        pcs[r.pc]+=1;run(g)
    assert not unexpected and r.pc in (next_pc,0xc100),(case,hex(site),unexpected,hex(r.pc))
    read=fn('GB_read_memory',U8,P,U16)
    state=dict(patched=patched,site=f'{site:04X}',kind=kind,case=case,timeout=timeout,exit=f'{r.pc:04X}',e=r.de&255,bc=r.bc,hl=r.hl,af=r.af,sp=r.sp,locals=bytes(read(g,local_sp+i) for i in range(len(local))).hex(),c005=read(g,0xc005),tx_count=len(tx),tx=bytes(tx).hex(),rx_count=len(replies),status_reads=sum(per_tx_status),cleanup_calls=pcs[0x225],effective_cart_writes=0,blocked_cart_writes=len(blocked),stack_balanced=(r.sp==local_sp+len(local)+2) if r.pc==0xc100 else r.sp==local_sp)
    assert state['stack_balanced'],state
    assert state['c005']==0 and all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked)
    if timeout:
        assert len(tx)==timeout and len(replies)==timeout-1 and sum(per_tx_status)==65536+timeout-1
        if patched:
            assert r.pc==0xc100 and r.de&255==0xd3 and state['locals']==local.hex(),state
            if kind=='command' or kind=='retry':assert pcs[0x225]==1
            elif active:assert pcs[0x225]==1
            else:assert pcs[0x225]==0
        else:assert r.pc==next_pc
    else:
        assert r.pc==next_pc and r.de&255==response,(state,response)
        if kind=='command' or kind=='retry':
            assert len(tx)==9 and len(replies)==9 and sum(per_tx_status)==9
            pkt=args[:1]+args[1:][::-1]
            assert bytes(tx)==bytes([255])+pkt+bytes([crc7(pkt),255,255])
        else:assert len(tx)==len(replies)==sum(per_tx_status)==1
        stored=(kind=='command' or (kind=='byte' and not saved))
        assert state['locals']==((bytes([response])+local[1:]) if stored else local).hex(),state
    free(g);dealloc(g);return state

if __name__=='__main__':
    results=[]
    for kind,sites in [('command',[s for s,_ in SITES]),('retry',[RETRY]),('byte',[t[0] for t in BYTE_SITES])]:
        for site in sites:
            for case,resp,fail,sp in [('success',0,False,0xcfe0),('raw-D3',0xd3,False,0xcfff),('timeout',0,1,0xcfe0)]+([('late-response-timeout',0,9,0xcfe0)] if kind!='byte' else []):
                pair=[trial(fixed,site,kind,case,resp,fail,sp) for fixed in (False,True)]
                if not fail:
                    for k in ['exit','e','bc','hl','af','sp','locals','tx_count','tx','rx_count','status_reads','cleanup_calls','blocked_cart_writes']:
                        assert pair[0][k]==pair[1][k],(k,pair)
                results.extend(pair);print(kind,hex(site),case,'PASS',file=sys.stderr)
    print(json.dumps(dict(archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),r22_source_sha256=sha((Path(sys.argv[3])/'r22_repair_replay.py').read_bytes()),r24_source_sha256=sha((Path(sys.argv[4])/'full_command_replay.py').read_bytes()),hardware_access=False,physical_reset_verified=False,full_initialization_verified=False,effective_cart_writes=0,trials=results,guard_fixture_bytes=sum(1 for k in guard if k>=0x7100)),indent=2))
