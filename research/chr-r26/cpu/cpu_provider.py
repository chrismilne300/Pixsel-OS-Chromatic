"""R26 raw fixture sector provider: R25 actual CPU code, no hardware/image output.
Artificial SDHC status/data only; no physical CRC, startup or recovery claim.
Fresh isolated caller per LBA. An independent reference gate is required for FAT consumers.
"""
import hashlib, sys
from pathlib import Path
from collections import Counter
SOURCE_PINS={
"chr-r25/composition/compose.py":"44ebe37d1e2f432401a5bc750afc6a6b31e52fffcf934beacecc887a7364d704",
"chr-r25/composition/compose_extended.py":"66f6951eef72bdcba317229086a218f15c5f8d2166b28aa0ab2cf61701007648",
"chr-r25/guards/guard_replay.py":"f71d4f9bdd7e5262d23c5e1e524446f240e17d7e7cf6f8324662848f0627232c",
"chr-r25/fast/fast_command_replay.py":"0df04c7cc4a6ea65bc900022e182e37c662b2abbac709f72f878086711ec2ced",
"chr-r25/fast/composed_caller_replay.py":"a75c5d78a3d308b88b86f380cceac92649505cb06e56815c7dc15eb46e60ac6b"}
def digest(b):return hashlib.sha256(b).hexdigest()
def clean_source(root,name):
    blob=(root/name).read_bytes()
    assert digest(blob)==SOURCE_PINS[name],name
    return blob.decode()

def build_fixture(archive,lib,prior_root):
    root=Path(prior_root).resolve()
    for name in SOURCE_PINS:clean_source(root,name)
    p=root/'chr-r25/composition/compose_extended.py'
    src=clean_source(root,'chr-r25/composition/compose_extended.py')
    before=src.split("capture('guard_pairs'",1)[0]
    assert before!=src
    argv=sys.argv;path=sys.path[:];bc=sys.dont_write_bytecode
    names=['token_helper_replay','r22_repair_replay','native_crc','full_command_replay','fast_command_replay']
    prev={name:sys.modules.pop(name,None) for name in names}
    try:
        sys.dont_write_bytecode=True
        sys.argv=[str(p),str(Path(archive).resolve()),str(Path(lib).resolve()),str(root),str(root/'chr-r25/guards'),str(root/'chr-r25/fast')]
        ns={'__file__':str(p),'__name__':'r26_layout'}
        exec(compile(before,str(p),'exec'),ns)
        r=ns['r'];fixture=dict(ns['composed']);assert ns['cursor']-0x09f1==247
        for lo,hi in ((0xe22,0xf1e),(0x219,0x228),(0x22b,0x22e),(0x3ce,0x3f5)):
            fixture.update((a,r.rom[a]) for a in range(lo,hi))
        fixture[0x203]=1
        assert r.rom[0xe88:0xe8b]==bytes.fromhex('CD DD 0F')
        assert r.rom[0xf16:0xf19]==bytes.fromhex('CD 25 02')
        for site,name in ((0xe88,'caller_stop'),(0xf16,'caller_failure')):
            fixture.update((site+i,b) for i,b in enumerate(ns['ins'](0xcd,name)))
        return r,fixture
    finally:
        sys.argv=argv;sys.path[:]=path;sys.dont_write_bytecode=bc
        for name in names:
            sys.modules.pop(name,None)
            if prev[name] is not None:sys.modules[name]=prev[name]

class CpuSectorProvider:
    """Raw fixture transport: read_sector(lba, fault=None)->bytes|None. Never a media API."""
    faults={None,'cmd_tx_timeout','cmd_rx_timeout','token_timeout','bad_status','corrupt_payload'}
    def __init__(self,archive,lib,prior_root,source,*,fast_dir=None):
        assert callable(source)
        if fast_dir is not None:assert Path(fast_dir).resolve()==(Path(prior_root)/'chr-r25/fast').resolve()
        self.source=source
        self.r,self.fixture=build_fixture(archive,lib,prior_root)
        self.records=[]

    def read_sector(self,lba,fault=None):
        if type(lba) is not int or not 0<=lba<=0xffffffff:raise ValueError('invalid LBA')
        if fault not in self.faults:raise ValueError('invalid fixture fault')
        h=self.r;fixture=self.fixture
        g=h.init(h.alloc(),2)
        c=h.c;pix=(c.c_uint32*(160*144))();h.pixset(g,pix);h.rgb_set(g,h.rgb)
        blank=c.create_string_buffer(bytes(32768));h.load(g,blank,32768)
        boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
        bootbuf=c.create_string_buffer(bytes(boot));h.bootload(g,bootbuf,256);h.turbo(g,True,True)
        r=h.reg(g).contents
        try:
            for _ in range(20):
                if r.pc==0x100:break
                h.run(g)
            assert r.pc==0x100
            sp=0xcfe0
            for i,w in enumerate((0xc100,lba&65535,lba>>16,0xc400,1)):
                h.write(g,sp+2*i,w&255);h.write(g,sp+2*i+1,w>>8)
            for i in range(1024):h.write(g,0xc400+i,0x5a)
            h.write(g,0xc3ff,0xa5)
            for i in range(4):h.write(g,0xc001+i,255)
            r.sp=sp;r.pc=0xe5f;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
            read=h.fn('GB_read_memory',h.U8,h.P,h.U16)
            active=None;commands=[];stream=b'';stream_reads=0;source_lbas=[];expected=None
            blocked=[];unexpected=[];written=[];pcs=Counter()
            fail_tx=1 if fault=='cmd_tx_timeout' else 9 if fault=='cmd_rx_timeout' else 0
            @h.RT
            def rd(_g,a,v):
                nonlocal stream_reads,stream,expected
                if a in fixture:return fixture[a]
                if a==0xbf00:
                    if active is None or not active['tx']:
                        unexpected.append(('unexpected status',a));return 0
                    active['status_reads']+=1;active['last_status_reads']+=1
                    return 0 if fail_tx==len(active['tx']) else 0x40
                if a==0xbe00:
                    if active is not None:
                        packet=bytes(active['tx']);active['rx']+=1
                        if active['rx']!=1 or len(packet)!=9 or packet[:2]!=b'\xff\x52' or packet[6:]!=b'\xff'*3:
                            unexpected.append(('unexpected packet',packet.hex()));return 1
                        wire_lba=int.from_bytes(packet[2:6],'big');active['wire_lba']=wire_lba
                        if fault=='bad_status':return 1
                        # Actual CPU packet selects the sector, not caller request variable.
                        try:
                            source_lbas.append(wire_lba)
                            expected=bytes(self.source(wire_lba))
                            if len(expected)!=512:raise ValueError('sector length')
                        except Exception as e:
                            active['source_error']=type(e).__name__;return 1
                        payload=expected
                        if fault=='corrupt_payload':payload=bytes([payload[0]^1])+payload[1:]
                        stream=b'' if fault=='token_timeout' else b'\xff\xfe'+payload+b'\xff'
                        return 0
                    stream_reads+=1
                    return stream[stream_reads-1] if stream_reads<=len(stream) else 0xff
                if a<0x8000 or 0xa000<=a<0xc000:
                    unexpected.append(('unqualified read',a));return 0
                return v
            @h.WT
            def wr(_g,a,v):
                if 0xc000<=a<0xe000:
                    if 0xc3ff<=a<0xc800:written.append((a,v))
                    return True
                blocked.append((a,v))
                if a==0xbe00:
                    if active is None:unexpected.append(('unqualified TX',a))
                    else:active['tx'].append(v);active['last_status_reads']=0
                return False
            h.read_cb(g,rd);h.write_cb(g,wr)
            for step in range(1,1000000):
                if r.pc==0xc100:break
                if active is not None and r.pc==active['return_pc']:
                    active['e']=r.de&255;active['carry']=bool(r.af&0x10);active=None
                if r.pc==0xb0f:
                    assert active is None and not commands
                    cmd=read(g,r.sp+2);assert cmd==0x52
                    arg=int.from_bytes(bytes(read(g,r.sp+3+i) for i in range(4)),'little')
                    active=dict(command=cmd,argument=arg,return_pc=read(g,r.sp)|(read(g,r.sp+1)<<8),tx=[],rx=0,status_reads=0,last_status_reads=0)
                    commands.append(active)
                assert not unexpected,(lba,unexpected)
                assert r.pc in fixture,(lba,hex(r.pc),step)
                pcs[r.pc]+=1;h.run(g)
            assert not unexpected and r.pc==0xc100 and r.sp==sp+2 and active is None
            assert len(commands)==1
            command=commands[0];pkt=bytes(command['tx'])
            ref_pkt=b'\xff\x52'+lba.to_bytes(4,'big')+b'\xff'*3
            assert pkt==ref_pkt[:len(pkt)] and command['argument']==lba
            e=r.de&255
            cur=int.from_bytes(bytes(read(g,0xc001+i) for i in range(4)),'little')
            payload=bytes(read(g,0xc400+i) for i in range(512))
            sentinel=read(g,0xc3ff)==0xa5 and bytes(read(g,0xc600+i) for i in range(512))==b'\x5a'*512
            assert sentinel
            assert all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked)
            result=None
            if e==0:
                assert len(pkt)==9 and command['wire_lba']==lba and source_lbas==[lba]
                assert not command['carry'] and command['e']==0 and command['rx']==1
                assert stream_reads==515 and cur==((lba+1)&0xffffffff)
                assert written==[(0xc400+i,b) for i,b in enumerate(payload)]
                assert payload==stream[2:514]
                result=payload
            else:
                assert cur==0xffffffff and not written and payload==b'\x5a'*512
                if fail_tx:
                    assert command['e']==255 and command['carry']
                    assert command['last_status_reads']==65536 and len(pkt)==fail_tx and command['rx']==0
                    assert not source_lbas and stream_reads==0 and e==0xd2
                elif fault=='token_timeout':
                    assert e==0xd3 and stream_reads==65537 and command['wire_lba']==lba
                else:
                    assert e==0xd2 and stream_reads==0
            command['tx']=pkt.hex()
            self.records.append(dict(lba=lba,fault=fault,packet=command,source_lbas=source_lbas,
                packet_lba=command.get('wire_lba'),status=e,success=result is not None,
                returned_bytes=0 if result is None else len(result),
                payload_sha256=None if result is None else digest(result),
                source_sha256=None if expected is None else digest(expected),
                copy_writes=len(written),stream_reads=stream_reads,stack_balanced=True,
                guard_bytes_unchanged=sentinel,cursor=cur,steps=step-1,
                blocked_cart_writes=len(blocked),effective_cart_writes=0,
                physical_hardware=False))
            return result
        finally:
            h.free(g);h.dealloc(g)
