"""R50 integration: exact stock CPU routines on synthetic FAT32, no hardware.
Args: owner_capture.gb, SameBoy.so, R45 .py,
 R42 image fixture .py, R43 compiled catalogue.so
PYTHONPATH: R46, R44/reference, R43/transport.
"""
import ast,sys,tempfile,os,struct,json,hashlib
from pathlib import Path
from native_provider import NativeFixture,git_blob
from sector_gate import SectorGate,Rejected
from sector_bridge import FixtureSession,SectorClient
from snapshot_reader import Reader,Refused,Snapshot
raw=Path(sys.argv[4]).read_bytes()
assert git_blob(raw)=='a605df62a063a1545d40b7899b216a5d175f8b15'
tree=ast.parse(raw);wanted={'BASE','RES','FSZ','SECTORS','FAT','DATA','CAP','EOC','p16','p32','lba','sfn','lfn','bytes_fixture','PAYLOADS','CHAINS','build'}
nodes=[n for n in tree.body if (isinstance(n,ast.Assign) and set(k.id for t in n.targets for k in ast.walk(t) if isinstance(k,ast.Name)) and set(k.id for t in n.targets for k in ast.walk(t) if isinstance(k,ast.Name))<=wanted) or (isinstance(n,ast.FunctionDef) and n.name in wanted)]
ns={'struct':struct};exec(compile(ast.Module(body=nodes,type_ignores=[]),'fixture_test.py','exec'),ns)
lib=Path(sys.argv[5]);out=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def refuse(f):
    try:f()
    except (Refused,Rejected):return
    raise AssertionError('expected refusal')
class Session:
    def __init__(self,snapshot,model,kind,fault=None,at=None):
        self.last=snapshot.last
        self.native=NativeFixture(model,snapshot._read,self.last,kind,fault,at)
        self.gate=SectorGate(self.native.observe,self.last,{x:sha(snapshot._read(x)) for x in (0,ns['BASE'])})
        self.session=FixtureSession(b'PIXSEL-R50-MODEL',1,self.last,self.gate.read)
        self.client=SectorClient(self.session)
    def close(self):self.client.close();self.native.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    def sample(self):
        n=self.native
        return dict(cpu_calls=n.steps,init_calls=n.init_steps,observations=n.records,commands=n.commands,accepted=self.gate.accepted,attempts=self.gate.attempts,blocked_stores={hex(k):v for k,v in n.blocked.items()},effective_cart_writes=0)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'fixture.img';ns['build'](p)
    with Snapshot(p) as snapshot:
        for model,kind in ((2,'sdhc'),(517,'sdsc')):
            with Session(snapshot,model,kind) as s,Reader(lib,s) as r:
                r.mount();assert [x['name'] for x in r.rows()]==['ALPHA.GB','Pixsel Lab Demo.gbc','GB']
                files={}
                for name in ('ALPHA.GB','Pixsel Lab Demo.gbc'):
                    b=r.read(name);assert b==ns['PAYLOADS'][name];files[name]=sha(b)
                r.enter('GB');b=r.read('MILO.GBC');assert b==ns['PAYLOADS']['MILO.GBC'];files['MILO.GBC']=sha(b)
                commands=[x for x in s.native.commands if x['command']==0x52]
                assert commands[0]['arg']==0 and commands[1]['arg']==ns['BASE']*(512 if kind=='sdsc' else 1)
                assert any(x['command_count']==0 for x in s.native.records)
                out.append(dict(case=kind,model=model,files=files,**s.sample()))
        for fault,at in (('status',0),('token',0),('crc',ns['BASE']),('data',ns['lba'](5))):
            with Session(snapshot,517,'sdhc',fault,at) as s,Reader(lib,s) as r:
                refuse(r.mount);assert not r.rows() and s.gate.closed
                before=s.native.steps
                refuse(lambda:s.gate.read(at));assert before==s.native.steps
                out.append(dict(case=fault,model=517,gate_error=s.gate.error,**s.sample()))
        # Repeated LBA after successful read must issue a new CMD18,
        # and a fault on that repeated read must never publish stale data.
        with Session(snapshot,517,'sdhc') as s:
            expected=snapshot._read(0)
            assert s.gate.read(0)==expected and s.gate.read(0)==expected
            assert [x['command_count'] for x in s.native.records]==[2,2]
            assert s.native.records[-1]['bytes_copied']==512
            s.native.fault='status';s.native.at=0
            refuse(lambda:s.gate.read(0));assert s.native.records[-1]['status']==0xd2
            steps=s.native.steps;refuse(lambda:s.gate.read(0));assert s.native.steps==steps
            out.append(dict(case='same_lba_fresh_then_fault',model=517,gate_error=s.gate.error,**s.sample()))
        # Fault late in a file must wipe the existing C caller destination.
        import ctypes as C
        with Session(snapshot,517,'sdhc','crc',ns['lba'](10)+2) as s,Reader(lib,s) as r:
            r.mount()
            buf=(C.c_uint8*32768)(*([0x77]*32768))
            assert not r.lib.px43_read(r.ptr,0,buf,len(buf))
            assert not any(buf) and not r.rows() and s.gate.closed
            steps=s.native.steps;refuse(lambda:s.gate.read(0));assert s.native.steps==steps
            out.append(dict(case='late_file_crc',model=517,zeroed_bytes=len(buf),gate_error=s.gate.error,**s.sample()))
        snapshot.unchanged()
print(json.dumps(dict(qualification='exact capture CPU + synthetic peripheral + existing host catalogue',physical_access=False,cases=len(out),results=out),indent=2))
