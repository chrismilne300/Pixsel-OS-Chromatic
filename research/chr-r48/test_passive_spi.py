"""Synthetic capture regression using R42 fixture and unchanged R44 reader."""
import ast,sys,tempfile,json,struct,copy,os
from pathlib import Path
from binascii import crc_hqx
from hashlib import sha256
from passive_spi import Captured,decode,Refused,Reader
from snapshot_reader import capture
root=Path(sys.argv[1])
lib=Path(sys.argv[2])
tree=ast.parse((root/'fixture_test.py').read_text())
wanted={'BASE','RES','FSZ','SECTORS','FAT','DATA','CAP','EOC','p16','p32','lba','sfn','lfn','bytes_fixture','PAYLOADS','CHAINS','build'}
nodes=[n for n in tree.body if (isinstance(n,ast.Assign) and set(k.id for t in n.targets for k in ast.walk(t) if isinstance(k,ast.Name)) and set(k.id for t in n.targets for k in ast.walk(t) if isinstance(k,ast.Name))<=wanted) or (isinstance(n,ast.FunctionDef) and n.name in wanted)]
ns={'struct':struct}
exec(compile(ast.Module(body=nodes,type_ignores=[]),'fixture_test.py','exec'),ns)
def interval(lba, blocks, mode='block',multi=False):
    tx=bytearray();rx=bytearray()
    def add(a,b):assert len(a)==len(b);tx.extend(a);rx.extend(b)
    add(b'\xff',b'\xff')
    packet=bytes([0x52 if multi else 0x51])+ (lba*(512 if mode=='byte' else 1)).to_bytes(4,'big')+b'\x01'
    add(packet,b'\xff'*6);add(b'\xff\xff',b'\xff\x00')
    for b in blocks:
        framed=b'\xff\xfe'+b+crc_hqx(b,0).to_bytes(2,'big');add(b'\xff'*len(framed),framed)
    if multi:
        add(b'\x4c\x00\x00\x00\x00\x01',b'\xff'*6)
        add(b'\xff'*6,b'\x12\xff\x00\x00\x00\xff')
    add(b'\xff',b'\xff')
    return {'mosi':tx.hex(),'miso':rx.hex()}
results=[]
def okay(name,**extra):results.append({'case':name,**extra})
def deny(name,fn):
    try:fn()
    except Refused as e:okay(name,refusal=str(e));return
    raise AssertionError(name)
with tempfile.TemporaryDirectory() as td:
    img=Path(td)/'existing-fixture.img';ns['build'](img)
    before=img.stat()
    reference=capture(lib,img,'','ALPHA.GB')
    fd=os.open(img,os.O_RDONLY)
    def data(lba):return os.pread(fd,512,lba*512)
    lbas=sorted({r['lba'] for r in reference['trace']})
    def build_capture(mode):
        return {'schema':'px48-paired-spi-v1','addressing':mode,
                'intervals':[interval(lba,[data(lba)],mode) for lba in lbas]}
    cap=build_capture('block')
    for mode in ('block','byte'):
        c=Captured(build_capture(mode),reference)
        with Reader(lib,c) as r:
            r.mount();assert r.rows()==reference['rows']
            b=r.read('ALPHA.GB');assert b==ns['PAYLOADS']['ALPHA.GB']
        okay(mode+' captured-sector-only catalogue and file',sectors=len(c.blocks),file_sha256=sha256(b).hexdigest(),bytes=len(b))
    first=ns['BASE'];multi=interval(first,[data(first),data(first+1)],multi=True)
    decoded=decode(multi,'block',ns['CAP']-1)
    assert [(lba,b) for lba,b,_ in decoded]==[(first,data(first)),(first+1,data(first+1))]
    okay('CMD18 two blocks including CRC and CMD12',bytes=1024)
    deny('wrong addressing mode',lambda:Captured({**cap,'addressing':'byte'},reference))
    deny('no MBR',lambda:Captured({**cap,'intervals':cap['intervals'][1:]},reference))
    deny('no partition VBR',lambda:Captured({**cap,'intervals':[cap['intervals'][0]]},reference))
    for name,delta in [
        ('truncated response',lambda x:{**x,'miso':x['miso'][:-2]}),
        ('payload bit corruption',lambda x:{**x,'miso':x['miso'][:24]+f'{int(x["miso"][24:26],16)^1:02x}'+x['miso'][26:]}),
        ('command change to write',lambda x:{**x,'mosi':x['mosi'][:2]+'58'+x['mosi'][4:]}),
        ('extra unknown trailing byte',lambda x:{'mosi':x['mosi']+'ff','miso':x['miso']+'00'}),
        ('missing stop',lambda x:{k:v[:-26] for k,v in x.items()}),
    ]:
        deny(name,lambda:decode(delta(multi if name=='missing stop' else cap['intervals'][0]),'block',ns['CAP']-1))
    deny('coherently wrong data with valid CRC',lambda:Captured({**cap,'intervals':[interval(0,[bytes(512)])]+cap['intervals'][1:]},reference))
    deny('duplicate conflicting reference',lambda:Captured(cap,{**reference,'trace':reference['trace']+[{'lba':0,'sha256':'0'*64}]}))
    # MBR + VBR alone are not enough to list ROMs. No fixture fallback.
    c=Captured({**cap,'intervals':[interval(i,[data(i)]) for i in (0,first)]},reference)
    with Reader(lib,c) as r:
        deny('missing directory/FAT sectors fail catalogue',r.mount)
        assert c.closed
        deny('terminal after missing sector',lambda:c.read(0))
    # Explicit SD read response failure.
    x=copy.deepcopy(cap['intervals'][0]);x['miso']=x['miso'][:16]+'04'+x['miso'][18:]
    deny('nonzero R1',lambda:decode(x,'block',ns['CAP']-1))
    os.close(fd)
    after=img.stat();assert (before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    okay('temporary fixture unchanged after creation')
print(json.dumps({'qualification':'synthetic_paired_SPI_capture_only','physical_io':False,'cases':len(results),'results':results},indent=2))
