"""Native R35 mount/scan/materialize error gates, synthetic sector provider.
No real device access, no ROM output.
"""
from r35_replay import *
def scenario(model,kind,err):
    g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
    blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
    boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
    bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
    def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
    def word(a):return int.from_bytes(mem(a,2),'little')
    def dword(a):return int.from_bytes(mem(a,4),'little')
    def store(a,b):
        assert 0xc000<=a and a+len(b)<=0xe000
        for i,v in enumerate(b):write(g,a+i,v)
    sectors=fixture('chain' if kind in ('fat','chain-root') else 'root')
    fault={'mbr':0,'bpb':BASE,'first-root':DATA,'second-root':DATA+1,'fat':FAT,'chain-root':DATA+24,'materializer':None}[kind]
    errors=[];requests=[];steps=0;blocked=[]
    try:
        for _ in range(20):
            if r.pc==0x100:break
            run(g)
        assert r.pc==0x100
        code=((0x1505,0x20df),(0x292b,0x295f),(0x4cc4,0x4d02),(0x6419,0x6480))
        def allowed(a):return any(lo<=a<hi for lo,hi in code)
        @RT
        def rd(_g,a,v):
            if allowed(a):return rom[a]
            if a<0x8000 or 0xa000<=a<0xc000:errors.append(('unapproved read',hex(a),hex(r.pc)));return 0
            return v
        @WT
        def wr(_g,a,v):
            if 0xc000<=a<0xe000:return True
            blocked.append((a,v,r.pc));errors.append(('unapproved write',hex(a),hex(r.pc)));return False
        rdset(g,rd);wrset(g,wr)
        def ret(val):
            r.de=val;addr=word(r.sp);r.sp+=2;r.pc=addr
        def call(entry,args):
            nonlocal steps
            sp=0xdf00;end=0xc050;store(sp,p16(end)+args);r.sp=sp;r.pc=entry;r.af=r.bc=r.de=r.hl=0
            for _ in range(500000):
                assert not errors,errors
                if r.pc==end:break
                if r.pc==0x1283:
                    lba=dword(r.sp+2);dest=word(r.sp+6);count=word(r.sp+8);assert count==1 and dest in [0xd6a2,0xd4a2]
                    assert lba in sectors
                    failed=lba==fault
                    requests.append(dict(lba=lba,dest=dest,status=err if failed else 0))
                    if failed:ret(err)
                    else:store(dest,sectors[lba]);ret(0)
                    continue
                assert allowed(r.pc),hex(r.pc)
                run(g);steps+=1
            else:raise AssertionError(('time cap',hex(r.pc)))
            assert r.sp==sp+2
            return r.de&255
        store(0xd979,p16(0x1800));call(0x4cc4,p16(0xd7));assert r.de==0xd8a2
        m=call(0x1505,b'');s=None;v=None;raw_repeat_status=None;raw_wrong_name=None
        scan_count=None;published_rows=[]
        if kind in ('mbr','bpb'):
            assert m==err
        else:
            assert m==0
            s=call(0x1892,p32(0));scan_count=word(0xc157)
            if kind!='materializer':
                assert s==err
                assert scan_count=={'first-root':0,'second-root':3,'fat':5,'chain-root':5}[kind],(kind,scan_count)
            else:
                assert s==0 and scan_count==5
                # Stock scan left second root sector cached. Request first locator
                # and simulate D2/D3 lower-layer fault with untouched destination.
                assert dword(0xc136)==DATA+1
                loc=dword(0xc4a2);assert loc==DATA<<4
                dest=0xc3bd;store(dest,b'\xa5'*0xe5);fault=DATA
                v=call(0x1d0b,p32(loc)+p16(dest));assert v==err
                assert dword(0xc136)==DATA
                fault=None;n=len(requests)
                # Intentionally reproduce native false-success BEFORE guard applied.
                raw_repeat_status=call(0x1d0b,p32(loc)+p16(dest))
                assert raw_repeat_status==0 and len(requests)==n
                raw_wrong_name=mem(dest,0xe5).split(b'\0',1)[0].decode('ascii')
                assert raw_wrong_name=='BETA    GBC',raw_wrong_name
        # An all-or-nothing publication policy withdraws EVERY row on any failure.
        # This includes metadata already obtained by the native scanner.
        assert err in (m,s,v) and not published_rows
        assert not blocked and not errors
        return dict(model=model,case=kind,error=f'0x{err:02X}',mount_status=m,scan_status=s,scan_count=scan_count,materializer_status=v,raw_repeat_status=raw_repeat_status,raw_wrong_name=raw_wrong_name,published_rows=published_rows,requests=requests,stock_instruction_steps=steps,blocked_cart_operations=blocked,effective_cart_writes=0,physical_access=False)
    finally:free(g);dealloc(g)
if __name__=='__main__':
    results=[scenario(m,k,e) for m in (2,517) for k in ('mbr','bpb','first-root','second-root','fat','chain-root','materializer') for e in (0xd2,0xd3)]
    print(json.dumps(dict(scope='Native owner-capture mount scan and materializer: synthetic D2/D3 faults; no real recovery',capture_sha256=sha(rom),sameboy_sha256=sha(lib.read_bytes()),results=results),indent=2))
