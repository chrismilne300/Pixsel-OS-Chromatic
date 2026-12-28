from chr_r08_kaico_cfg import *
from itertools import groupby
from pathlib import Path
import argparse
p=argparse.ArgumentParser()
p.add_argument('archive',type=Path)
args=p.parse_args()
table=Path(__file__).with_name("Opcodes.json").read_bytes()
assert gitblob(table)=="6d5e4f309252ce6fa6b0716738ffdd5a1501747d"
for name, blob in [('chr_r07_kaico_static.py','34561e56565d34c5cb30721948e26c228b38bdbe'),('chr_r08_kaico_cfg.py','292aad53a7954515574c2e275bad255635232e5c')]:
    assert gitblob(Path(__file__).with_name(name).read_bytes())==blob
d=json.loads(table)['unprefixed'];lens=[d[f"0x{i:02X}"]["bytes"] for i in range(256)];lens[0xcb]=2
tests(lens)
data=args.archive.read_bytes(); assert len(data)==25753 and sha256(data).hexdigest()==ARCHIVE_SHA
with ZipFile(BytesIO(data)) as z:
    b=z.read('EDGB/GBOS.GB')
assert len(b)==32768 and sha256(b).hexdigest()==OS_SHA
seen,conf,stops,_=walk(b,lens)
print("CFG entry R08",len(seen),len(conf),sum(stops.values()),"stops",str(sorted(stops.items())))
merged=set()
for root in (0x100,0x08e5):
    s,c,t,h=walk(b,lens,root);merged.update(i for a,n in s.items() for i in range(a,a+n))
    print("root",hex(root),"starts",len(s),"conflicts",len(c),"indirect",t['indirect_jp'])
    if root==0x08e5:
        seen.update(s);conf.update(c)
pads=[]
for v,group in groupby(range(0x216,0x8000),lambda i:b[i]):
    ix=list(group)
    if len(ix)>=12 and v in (0,255):pads.append((ix[0],ix[-1],len(ix),v))
print("overlay padding >=12 bytes of uniform FF or 00:")
for lo,hi,n,v in sorted(pads,key=lambda r:-r[2]):
    print("range=%04x-%04x size=%d value=%02x covered=%d"%(lo,hi,n,v,len(merged&set(range(lo,hi+1)))))
print("aligned immediate pointer/address uses")
for start,end in ((0x7C00,0x7CFF),(0x7CA1,0x7CFF),(0x0270,0x027F),(0x7d00,0x7fff),(0xc012,0xc019)):
    refs=[]
    for pc,n in sorted(seen.items()):
        if (pc not in conf and n==3 and b[pc] in OPS):
            imm=b[pc+1]|(b[pc+2]<<8)
            if start<=imm<=end:refs.append((f"{pc:04x}",OPS[b[pc]],f"{imm:04x}"))
    print("%04x-%04x"%(start,end),refs)
