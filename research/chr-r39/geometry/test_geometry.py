"""Deterministic geometry boundary fixtures. Reuse exact R35 fixture, no I/O to devices."""
import ast,hashlib,json,sys
from pathlib import Path
from dataclasses import asdict
from geometry import *
PIN='3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8'
fixture=Path(sys.argv[1])
raw=fixture.read_bytes()
assert hashlib.sha256(raw).hexdigest()==PIN
subset=[]
wanted={'BASE','RES','FSZ','FAT','DATA','SECTORS','p16','p32','sfn','lfn','fixture'}
for node in ast.parse(raw.decode()).body:
    if isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) and t.id in wanted for t in node.targets):
        subset.append(node)
    if isinstance(node,ast.FunctionDef) and node.name in wanted:
        subset.append(node)
ns={}
exec(compile(ast.Module(body=subset,type_ignores=[]),str(fixture),'exec'),ns)
disk=ns['fixture']('root')
mbr=bytes(disk[0]);bpb=bytes(disk[64]);cap=600064
assert validate(mbr,bpb,cap).max_cluster==74847
def change(b,offset,n,value):
    r=bytearray(b);r[offset:offset+n]=value.to_bytes(n,'little');return bytes(r)
def extra_partition(m=mbr,idx=1,start=700000,size=100,typecode=0x83):
    r=bytearray(m);o=446+idx*16;r[o+4]=typecode;r[o+8:o+12]=start.to_bytes(4,'little');r[o+12:o+16]=size.to_bytes(4,'little')
    return bytes(r)
records=[]
def run(name,fn,success,expected=None):
    try: result=fn()
    except GeometryError as e:
        assert not success,(name,e)
        records.append({'case':name,'expected':'reject','result':'reject','reason':str(e)})
        return
    assert success,(name,result)
    if expected is not None: assert result==expected,(name,result,expected)
    records.append({'case':name,'expected':'accept','result':'accept','value':asdict(result) if isinstance(result,(Partition,Geometry)) else result})
def geo(m=mbr,b=bpb,c=cap,p=0):
    return validate(m,b,c,p)
def bp(name,off,n,v,ok=False):
    run(name,lambda:geo(b=change(bpb,off,n,v)),ok)
def mb(name,off,n,v,ok=False):
    run(name,lambda:geo(m=change(mbr,off,n,v)),ok)
run('r35_root_geometry',geo,True)
g=geo()
run('MBR first entry',lambda:partition(mbr,cap),True,Partition(64,600064,600064,0,12))
run('occupied independent partition after FAT volume',lambda:geo(m=extra_partition(),c=800000),True)
m2=extra_partition(m=bytes(446)+bytes(64)+b'\x55\xaa',idx=2,start=64,size=600000,typecode=0x0c)
run('explicit third primary FAT32',lambda:geo(m=m2,p=2),True)
run('wrong primary selection',lambda:geo(m=m2),False)
run('negative index',lambda:geo(p=-1),False)
run('index out of range',lambda:geo(p=4),False)
run('boolean index',lambda:geo(p=True),False)
run('truncated MBR',lambda:geo(m=mbr[:-1]),False)
run('oversized BPB',lambda:geo(b=bpb+b'\x00'),False)
mb('MBR signature',510,2,0)
mb('invalid boot flag',446,1,1)
mb('wrong type FAT16',450,1,6)
mb('GPT protective type',450,1,0xee)
mb('unused type with stale fields',450,1,0)
mb('partition start=0',454,4,0)
mb('partition length=0',458,4,0)
mb('partition one sector beyond capacity',458,4,600001)
run('partition overlaps',lambda:geo(m=extra_partition(start=600000,size=100),c=800000),False)
run('secondary partition beyond capacity',lambda:geo(m=extra_partition(),c=cap),False)
run('hybrid GPT',lambda:geo(m=extra_partition(typecode=0xee),c=800000),False)
run('uint32 overflow partition',lambda:geo(m=change(mbr,454,4,0xffffffff),c=1<<32),False)
run('shorter card capacity',lambda:geo(c=cap-1),False)
run('zero card capacity',lambda:geo(c=0),False)
run('overflow card capacity',lambda:geo(c=(1<<32)+1),False)
bp('BPB signature',510,2,0)
bp('4096 byte logical sector unsupported',11,2,4096)
bp('zero sectors per cluster',13,1,0)
bp('nonpower-of-two sectors per cluster',13,1,3)
bp('128-sector cluster excluded by policy',13,1,128)
bp('zero reserved sectors',14,2,0)
bp('zero FAT copies',16,1,0)
bp('three FAT copies unsupported',16,1,3)
bp('FAT12/16 root entries',17,2,16)
bp('FAT12/16 total sectors',19,2,65535)
bp('FAT12/16 FAT size',22,2,1)
bp('hidden sector contradicts MBR',28,4,65)
bp('zero volume sectors',32,4,0)
bp('volume extends beyond MBR',32,4,600001)
bp('zero FAT size',36,4,0)
bp('FAT copies overflow data region',36,4,0xffffffff)
bp('small FAT capacity',36,4,1)
bp('reserved ext flags',40,2,0x100)
bp('active FAT index invalid',40,2,0x82)
bp('mirroring with extra active bits',40,2,1)
bp('nonzero filesystem version',42,2,1)
bp('root cluster=0',44,4,0)
bp('root cluster=1',44,4,1)
bp('root cluster high reserved bits',44,4,0xf0000002)
bp('root cluster past data range',44,4,g.max_cluster+1)
bp('FSInfo outside reserved sectors',48,2,32)
bp('backup boot outside reserved sectors',50,2,32)
bp('FSInfo=ffff interpreted absent',48,2,65535,True)
bp('backup boot=6',50,2,6,True)
bp('active FAT1 with no mirroring',40,2,0x81,True)
run('selected active FAT1 LBA',lambda:geo(b=change(bpb,40,2,0x81)).fat_start,True,696)
bp('single FAT copy',16,1,1,True)
bp('FAT32 min cluster count underflow via BPB total',32,4,524000)
bp('volume smaller than partition supported',32,4,599999,True)
# Exact exclusive-end arithmetic including final 32-bit LBA.
run('card LBA0',lambda:check_card_lba(cap,0),True,0)
run('last card LBA',lambda:check_card_lba(cap,cap-1),True,cap-1)
run('one-past card',lambda:check_card_lba(cap,cap),False)
run('negative LBA',lambda:check_card_lba(cap,-1),False)
run('zero count',lambda:check_card_lba(cap,0,0),False)
run('negative count',lambda:check_card_lba(cap,0,-1),False)
run('fractional LBA',lambda:check_card_lba(cap,1.0),False)
run('last 32-bit LBA permitted',lambda:check_card_lba(1<<32,0xffffffff),True,0xffffffff)
run('last 32-bit LBA count overflow',lambda:check_card_lba(1<<32,0xffffffff,2),False)
run('mount volume first',lambda:g.check_lba(64),True,64)
run('mount refuses MBR directly',lambda:g.check_lba(0),False)
run('mount refuses partition one-before',lambda:g.check_lba(63),False)
run('mount volume last',lambda:g.check_lba(g.volume_end-1),True,g.volume_end-1)
run('mount rejects volume end',lambda:g.check_lba(g.volume_end),False)
run('mount refuses straddling region',lambda:g.check_lba(g.volume_end-1,2),False)
run('stock malformed chain LBA 0x800004f8 rejected',lambda:g.check_lba(0x800004f8),False)
gshort=geo(b=change(bpb,32,4,599999))
run('mount refuses unused partition tail',lambda:gshort.check_lba(gshort.volume_end),False)
run('root start',lambda:g.cluster_lba(2),True,1296)
run('highest valid cluster',lambda:g.cluster_lba(g.max_cluster),True,g.data_start+(g.max_cluster-2)*8)
for x in [-1,0,1,g.max_cluster+1,0x0ffffff0,0x0ffffff7,0x0fffffff,0x10000002,True]:
    run('invalid cluster '+str(x),lambda x=x:g.cluster_lba(x),False)
# A partition may end exactly after 0xffffffff without wrapping.
endstart=(1<<32)-600000
mend=change(mbr,454,4,endstart);bend=change(bpb,28,4,endstart)
gend=geo(m=mend,b=bend,c=1<<32)
run('partition end sentinel 2^32',lambda:gend.volume_end,True,1<<32)
run('mounted final 32-bit LBA',lambda:gend.check_lba(0xffffffff),True,0xffffffff)
run('mounted final LBA count overflow',lambda:gend.check_lba(0xffffffff,2),False)
# Stress FAT32 maximum cluster number independently of card capacity.
largefat=(MAX_DATA_CLUSTER+2+127)//128
maxtotal=32+2*largefat+(MAX_DATA_CLUSTER-1)*8
large_m=change(mbr,458,4,maxtotal)
large_b=change(change(bpb,36,4,largefat),32,4,maxtotal)
run('maximum legal data cluster geometry',lambda:geo(m=large_m,b=large_b,c=maxtotal+64).max_cluster,True,MAX_DATA_CLUSTER)
run('first reserved cluster exceeds geometry',lambda:geo(m=change(large_m,458,4,maxtotal+8),b=change(large_b,32,4,maxtotal+8),c=maxtotal+72),False)
out={'scope':'pure offline geometry validation and LBA arithmetic; no physical device or native firmware','r35_fixture_sha256':PIN,'geometry_sha256':hashlib.sha256(Path(__file__).with_name('geometry.py').read_bytes()).hexdigest(),'cases_passed':len(records),'accepted':sum(x['result']=='accept' for x in records),'rejected':sum(x['result']=='reject' for x in records),'results':records}
print(json.dumps(out,indent=2))
