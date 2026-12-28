"""R37 stock native cache fault experiment. No hardware or ROM output.
Use exact R35 binary-pinned fixture and emulator bindings. Only lower transport
at 1283 is intercepted. This does not qualify actual controller recovery.
"""
from r35_replay import *
def cache_fault(model,kind,err,partial,guarded):
    g=init(alloc(),model)
    pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
    blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
    boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
    bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
    def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
    def word(a):return int.from_bytes(mem(a,2),'little')
    def dword(a):return int.from_bytes(mem(a,4),'little')
    host_write=False
    errors=[];requests=[];blocked=[];steps=0;fault=None
    def store(a,b):
        nonlocal host_write
        # Only host WRAM fixture seeds/invalidations, not device writes.
        assert 0xc000<=a and a+len(b)<=0xe000
        host_write=True
        try:
            for i,v in enumerate(b):write(g,a+i,v)
        finally:host_write=False
    sectors=fixture('root')
    # Use known distinct whole sectors for explicit cache test, after mount.
    old_lba,new_lba=(DATA,DATA+1) if kind=='dir' else (FAT,FAT+1)
    old_payload=bytes((11+3*i)&255 for i in range(512));new_payload=bytes((79+7*i)&255 for i in range(512))
    entry,tag,other_tag,buf,old_arg,new_arg=(0x1741,0xc136,0xc13a,0xd6a2,DATA,DATA+1) if kind=='dir' else (0x1797,0xc13a,0xc136,0xd4a2,0,1)
    try:
        for _ in range(20):
            if r.pc==0x100:break
            run(g)
        assert r.pc==0x100
        code=((0x1505,0x1891),(0x292b,0x295f),(0x4cc4,0x4d02),(0x6419,0x6480))
        def allowed(a):return any(lo<=a<=hi for lo,hi in code)
        @RT
        def rd(_g,a,v):
            if allowed(a):return rom[a]
            if a<0x8000 or 0xa000<=a<0xc000:
                errors.append(('unapproved read',hex(a),hex(r.pc)));return 0
            return v
        @WT
        def wr(_g,a,v):
            if 0xc000<=a<0xe000:return True
            blocked.append((a,v,r.pc));errors.append(('unapproved write',hex(a),hex(r.pc)));return False
        rdset(g,rd);wrset(g,wr)
        def ret(val):
            r.de=val;addr=word(r.sp);r.sp+=2;r.pc=addr
        def call(pc,args):
            nonlocal steps
            sp=0xdf00;end=0xc050
            store(sp,p16(end)+args);r.sp=sp;r.pc=pc;r.af=r.bc=r.de=r.hl=0
            for _ in range(50000):
                assert not errors,errors
                if r.pc==end:break
                if r.pc==0x1283:
                    lba=dword(r.sp+2);dest=word(r.sp+6);count=word(r.sp+8)
                    assert count==1 and dest in [0xd6a2,0xd4a2];assert lba in sectors
                    # Model a failed transport with either no destination writes or partially copied bytes.
                    failed=fault is not None and lba==new_lba
                    requests.append(dict(lba=lba,dest=dest,status=err if failed else 0,tag_before_transfer=dword(tag),copied_bytes=partial if failed else 512))
                    if failed:
                        if partial:store(dest,sectors[lba][:partial])
                        ret(err)
                    else:store(dest,sectors[lba]);ret(0)
                    continue
                assert allowed(r.pc),hex(r.pc)
                run(g);steps+=1
            else:raise AssertionError(('time cap',hex(r.pc)))
            assert r.sp==sp+2
            return r.de&255
        store(0xd979,p16(0x1800));call(0x4cc4,p16(0xd7));assert r.de==0xd8a2
        assert call(0x1505,b'')==0
        mount_requests=len(requests)
        sectors[old_lba]=old_payload;sectors[new_lba]=new_payload
        assert call(entry,p32(old_arg))==0 and mem(buf,512)==old_payload and dword(tag)==old_arg
        # Seed other cache tag so we can assert full invalidation on a guarded failure.
        store(other_tag,p32(1234))
        fault=True
        status=call(entry,p32(new_arg))
        assert status==err and dword(tag)==new_arg
        assert requests[-1]['tag_before_transfer']==new_arg
        torn=new_payload[:partial]+old_payload[partial:]
        assert mem(buf,512)==torn !=new_payload
        before_retry=len(requests);fault=None
        raw_retry_status=None;raw_false_success=False;blocked_retry=False;fresh_status=None
        stale_digest=sha(mem(buf,512))
        if guarded:
            # Reference fail-closed supervisor only: withdraw both caches, fail sticky.
            # No claim this can reset physical SD/controller or restore game-mode access.
            latched=True
            store(0xc136,b'\xff'*4);store(0xc13a,b'\xff'*4)
            assert dword(tag)==dword(other_tag)==0xffffffff
            def request_with_guard(arg):
                if latched:return None
                return call(entry,p32(arg))
            assert request_with_guard(new_arg) is None
            assert len(requests)==before_retry
            blocked_retry=True
            # Explicitly emulate independent confirmation that lower provider is again clean.
            # No actual hardware recovery path proposed.
            latched=False
            fresh_status=request_with_guard(new_arg)
            assert fresh_status==0 and len(requests)==before_retry+1
            assert mem(buf,512)==new_payload
        else:
            raw_retry_status=call(entry,p32(new_arg))
            assert raw_retry_status==0 and len(requests)==before_retry
            assert mem(buf,512)==torn!=new_payload
            raw_false_success=True
        assert not errors and not blocked
        return dict(model=model,cache=kind,guarded=guarded,lower_error=f'0x{err:02X}',copied_before_fault=partial,cache_tag_at_fault=new_arg,first_status=status,old_payload_sha=sha(old_payload),expected_payload_sha=sha(new_payload),stale_after_fault_sha=stale_digest,raw_retry_status=raw_retry_status,raw_false_success=raw_false_success,guarded_retry_blocked=blocked_retry,explicitly_clean_modeled_retry_status=fresh_status,final_payload_sha=sha(mem(buf,512)),sector_requests=requests[mount_requests:],stock_instruction_steps=steps,blocked_cart_operations=blocked,effective_cart_writes=0,physical_access=False)
    finally:free(g);dealloc(g)
if __name__=='__main__':
    results=[cache_fault(m,k,e,p,g) for m in (2,517) for k in ('dir','fat') for e,p in ((0xd2,0),(0xd3,0),(0xd3,128)) for g in (False,True)]
    print(json.dumps(dict(scope='Native owner-cache routine synthetic lower-read failure, no physical transport recovery',capture_sha256=sha(rom),sameboy_sha256=sha(lib.read_bytes()),results=results),indent=2))
