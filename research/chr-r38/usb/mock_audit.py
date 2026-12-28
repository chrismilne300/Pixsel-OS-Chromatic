"""Offline audit of exact upstream Cart Clinic CLI function bodies. No subprocess,
PySerial imports, ports, FPGA, cartridge, SD commands or physical access. Only
seven audited function defs are compiled from source after Git blob verification.
All traffic goes to an in-process fake and file fixtures stay in a temporary dir.
"""
import argparse, ast, collections, contextlib, hashlib, io, json, pathlib, struct, sys, tempfile, time, types
PIN='807070dde20de227aa9e41201beb580ab67337b4'
def gitblob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def load_selected(path):
    raw=pathlib.Path(path).read_bytes()
    assert gitblob(raw)==PIN
    tree=ast.parse(raw)
    names={'transact','write_cart','read_fram','select_bank','read_bytes','read_rom','load_rom','cmd_verify_rom','cmd_backup_save','cmd_loopback'}
    subset=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in subset}==names
    env=dict(sys=sys,struct=struct,hashlib=hashlib,Path=pathlib.Path,time=time,CMD_LOOPBACK=1,CMD_READ=2,CMD_WRITE=3,CMD_FLASH=4,FRAM_BANKS=4,FRAM_BANK_SIZE=0x2000,BANK=0x4000,BATCH=256,ISSI_IS29GL032_SIZE=4<<20)
    exec(compile(ast.Module(body=subset,type_ignores=[]),str(path),'exec'),env)
    return env
class Fake:
    def __init__(self,rom=b'',alias=0,short=False):
        self.rom=rom
        self.bank=0
        self.alias=alias
        self.short=short
        self.requests=collections.Counter()
        self.writes=[]
        self.reply=b''
    def write(self,data):
        assert len(data)%4==0
        out=bytearray()
        for cmd,a,d in struct.iter_unpack('<BHB',data):
            self.requests[cmd]+=1
            if cmd==1:
                out+=struct.pack('<BHB',cmd,a,d)
            elif cmd==3:
                self.writes.append((a,d))
                if a==0x3000:self.bank=(self.bank&255)|(d<<8)
                if a==0x2100:self.bank=(self.bank&0x100)|d
                out+=struct.pack('<BHB',cmd,a,d)
            elif cmd==2:
                idx=a if a<0x4000 else (self.bank*0x4000+(a-0x4000)) if a<0x8000 else None
                val=self.rom[idx] if idx is not None and idx<len(self.rom) else 0
                out+=struct.pack('<BHB',cmd,a^self.alias,val)
            else:raise AssertionError('unexpected fake opcode')
        self.reply=bytes(out)
        return len(data)
    def flush(self): pass
    def read(self,n):
        o=self.reply[:n];self.reply=self.reply[n:]
        return o[:-1] if self.short else o
def run(env):
    results=[]
    def execute(name,fn,fake):
        log=[]
        @contextlib.contextmanager
        def session():
            log.append('mock-enter')
            try:yield fake
            finally:log.append('mock-exit')
        env['cart_session']=session
        with contextlib.redirect_stdout(io.StringIO()):
            try:val=fn();code=0
            except SystemExit as ex:code=ex.code;val=None
        rec=dict(case=name,return_code=code,requests=dict(fake.requests),mapper_writes=fake.writes,modeled_session=log,result_len=len(val) if isinstance(val,bytes) else None)
        results.append(rec)
        return rec
    with tempfile.TemporaryDirectory() as z:
        env['SAVE_DIR']=pathlib.Path(z)
        for banks in (1,2,4):
            raw=bytearray((i%251 for i in range(banks*0x4000)))
            chk=0
            for v in raw[0x134:0x14d]:chk=(chk-v-1)&255
            raw[0x14d]=chk
            src=pathlib.Path(z)/f'test-{banks}.gb'
            src.write_bytes(raw)
            r=execute(f'verify_rom_{banks}_banks',lambda:env['cmd_verify_rom'](types.SimpleNamespace(rom=src,expect_sha256=None)),Fake(raw))
            assert r['return_code']==0 and r['requests'].get(3,0)==2*(banks-1) and r['requests'][2]==len(raw)
        r=execute('backup_save',lambda:env['cmd_backup_save'](types.SimpleNamespace(name='fake-only')),Fake())
        assert r['return_code']==0 and r['requests'][3]==6 and r['requests'][2]==32768 and (pathlib.Path(z)/'fake-only.sav').stat().st_size==32768
        r=execute('loopback',lambda:env['cmd_loopback'](None),Fake())
        assert r['requests']=={1:1}
        # Echo address only is falsified; data is still synthetic, not a hardware fault.
        r=execute('rom_upper_address_echo_alias',lambda:env['read_bytes'](f,[0x4000,0x4001]),f:=Fake(alias=0x4000))
        assert r['return_code']==0 and r['result_len']==2
        r=execute('ram_upper_address_echo_alias',lambda:env['read_fram'](f),f:=Fake(alias=0x2000))
        assert r['return_code']==0 and r['result_len']==32768
        r=execute('rom_low_address_echo_mismatch',lambda:env['read_bytes'](f,[0x4000]),f:=Fake(alias=1))
        assert str(r['return_code']).startswith('Address mismatch')
        r=execute('short_reply',lambda:env['read_bytes'](f,[0x4000]),f:=Fake(short=True))
        assert str(r['return_code']).startswith('Short reply')
    return results
if __name__=='__main__':
    results=run(load_selected(sys.argv[1]))
    print(json.dumps({'scope':'pure synthetic protocol replay, selected upstream Python functions only; no physical access','git_blob':PIN,'cases_passed':len(results),'results':results},indent=2))
