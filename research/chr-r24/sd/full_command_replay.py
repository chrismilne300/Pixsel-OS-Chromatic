#!/usr/bin/env python3
"""Command 0975 transport qualification using owner archive and pinned SameBoy.
No output ROM; emulator read callback injects only bounded original/fixture code.
Usage: python command_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR
"""
import sys
sys.path.insert(0,sys.argv[3])
from r22_repair_replay import *
from itertools import chain

class A:
    def __init__(self,addr):self.addr=addr;self.b=bytearray();self.l={};self.refs=[]
    def e(self,s):self.b.extend(bytes.fromhex(s))
    def label(self,name):self.l[name]=self.addr+len(self.b)
    def jr(self,op,name):
        self.e(op);self.refs.append((len(self.b),name,1));self.e('00')
    def call(self,name):
        self.e('CD');self.refs.append((len(self.b),name,2));self.e('0000')
    def finish(self):
        for pos,name,n in self.refs:
            value=self.l[name]
            if n==1:
                value-=self.addr+pos+1;assert -128<=value<=127
                self.b[pos]=value&255
            else:self.b[pos:pos+2]=value.to_bytes(2,'little')
        return bytes(self.b)

def compact_tail():
    q=A(0x0975)
    # Retain original 25-byte stack ABI, contiguous packet at SP+1..5
    # and CRC byte at SP+0. Replace compiler-generated shifting with copy.
    q.e('E8E7F81B7EF80177') # command
    q.e('F805545DF81C0604')
    q.label('args');q.e('2A121B05');q.jr('20','args')
    q.e('F801E5CD1D09F17BCBC7F80077') # original CRC routine, address and final bit

    q.e('CD2202') # original begin mode
    q.e('3EFF');q.call('send');q.jr('38','failure')
    q.e('F8010605') # original frame: five contiguous packet bytes SP+1..5
    q.label('loop');q.e('2AE5');q.call('send');q.e('E1');q.jr('38','failure')
    q.e('05');q.jr('20','loop')
    q.e('F8007E');q.call('send');q.jr('38','failure') # original CRC at SP+0
    q.e('3EFF');q.call('send');q.jr('38','failure')
    q.e('3EFF');q.call('send');q.jr('38','failure') # response after second dummy
    q.e('010108') # max 2049 additional polls, same original count
    q.label('poll');q.e('7B3C');q.jr('20','success')
    q.e('3EFF');q.call('send');q.jr('38','failure')
    q.e('0B78B1');q.jr('20','poll')
    q.label('success')
    # Preserve E across cleanup (known body clobbers A; explicit push is safer).
    q.e('CD2502E819B7C9') # preserve response, balanced frame, carry cleared
    q.label('failure')
    q.e('CD25021EFFE81937C9') # no receive or further TX; FF + carry on fail
    q.label('send')
    q.e('F533CD1F0233C9') # same one-byte arg stack as original, keep returned carry
    out=q.finish();assert 0x0975+len(out)<=0x0b0f
    return out,q.l
tail,labels=compact_tail()

def crc7(packet):
    crc=0
    for byte in packet:
        for bit in range(7,-1,-1):
            toggle=((crc>>6)^((byte>>bit)&1))&1
            crc=(crc<<1)&0x7f
            if toggle:crc^=0x09
    return (crc<<1)|1

def trial(compact,case,cmd,arg,response,polls=0,fail_tx=0,ready_at=1):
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
    r.sp=sp;r.pc=0x0975;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
    fixture=dict(code)
    for lo,hi in [(0x91d,0xb0f),(0x21f,0x228),(0x3ce,0x3f5)]:
        fixture.update((a,rom[a]) for a in range(lo,hi))
    if compact:
        # Remove all old tail bytes from executable callback, reclaim only
        # as fixture estimate, not validated free space in an image.
        for a_ in range(0x0975,0xb0f):fixture.pop(a_)
        fixture.update((0x0975+i,v) for i,v in enumerate(tail))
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
    packet=bytes([cmd])+arg.to_bytes(4,'big')
    expected=bytes([255])+packet+bytes([crc7(packet),255,255])
    # original and compact send same exact prefix
    assert bytes(tx[:min(9,len(tx))])==expected[:len(tx)],(case,bytes(tx[:9]).hex(),expected.hex())
    assert all(v==255 for v in tx[9:])
    assert pcs[0x222]==1 and pcs[0x225]==1
    if not fail_tx:
        n=9+min(polls,2049)
        assert len(tx)==n and len(rx)==n and (r.de&255)==(response if polls<=2049 else 255),(case,len(tx),len(rx),r.de&255,n)
        assert per_tx_status==[ready_at]*n and per_tx_data==[1]*n
        if compact:assert not r.af&0x10 # raw E=D3 is legitimate successful response
    elif compact:
        assert len(tx)==fail_tx and len(rx)==fail_tx-1
        assert per_tx_status[-1]==65536 and per_tx_data[-1]==0
        assert (r.de&255)==255 and r.af&0x10
    else:
        assert len(tx)>fail_tx if fail_tx<9 else len(tx)>=fail_tx
        assert per_tx_status[fail_tx-1]==65536 and per_tx_data[fail_tx-1]==0
    assert all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked)
    result=dict(compact=compact,case=case,cmd=f'{cmd:02X}',argument=f'{arg:08X}',e=r.de&255,carry=bool(r.af&0x10),tx_count=len(tx),tx_prefix=bytes(tx[:9]).hex(),rx_count=len(rx),poll_status_count=sum(per_tx_status),timeout_tx=fail_tx,mode_begin_calls=pcs[0x222],mode_end_calls=pcs[0x225],stack_balanced=True,blocked_cart_writes=len(blocked),effective_cart_writes=0)
    free(g);dealloc(g);return result

if __name__=='__main__':
    assert crc7(H('4000000000'))==0x95 and crc7(H('48000001AA'))==0x87
    cases=[('reset',0x40,0,1,0,0,1),('interface',0x48,0x1aa,1,0,0,1),('wide-argument',0x69,0x12345678,0,0,0,1),('raw-D3',0x7a,0,0xd3,0,0,1),('delayed-response',0x48,0x1aa,1,17,0,1),('poll-limit-success',0x40,0,1,2049,0,1),('poll-limit-none',0x40,0,1,2050,0,1),('ready-late',0x48,0x1aa,1,0,0,17)]
    # One injected timeout at each old static CALL context (ninth response and tenth poll included).
    cases += [(f'timeout-{n}',0x48,0x1aa,1,1 if n==10 else 0,n,1) for n in range(1,11)]
    results=[]
    for fixed in (False,True):
        for case,cmd,arg,response,polls,fail,ready in cases:
            result=trial(fixed,case,cmd,arg,response,polls,fail,ready);results.append(result);print(fixed,case,result['tx_count'],file=sys.stderr)
    print(json.dumps(dict(owner_archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),r22_source_sha256=sha((Path(sys.argv[3])/'r22_repair_replay.py').read_bytes()),original_command_bytes=0xb0f-0x0975,compact_command_bytes=len(tail),local_bytes_reclaimed=0xb0f-0x0975-len(tail),command_start='0975',command_end=f'{0x0975+len(tail)-1:04X}',hardware_access=False,effective_cart_writes=0,fixture_only=True,trials=results),indent=2))
