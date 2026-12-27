#!/usr/bin/env python3
"""Read-only static, entry-rooted SM83 control-flow overapproximation.
No ROM execution, no raw disassembly/payload export, no device rights/mapper assumptions.
"""
from collections import Counter,deque
from hashlib import sha1,sha256
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json,runpy,sys
from chr_r07_kaico_static import ARCHIVE_SHA,OS_SHA,scan,X_REGS
ILLEGAL={0xd3,0xdb,0xdd,0xe3,0xe4,0xeb,0xec,0xed,0xf4,0xfc,0xfd}
JP={0xc3,0xc2,0xca,0xd2,0xda}; JR={0x18,0x20,0x28,0x30,0x38}
CALL={0xcd,0xc4,0xcc,0xd4,0xdc}; RETC={0xc0,0xc8,0xd0,0xd8}
RST=set(range(0xc7,0x100,8))
OPS={0xfa:"read",0xea:"write",0x21:"hl_imm",0x01:"bc_imm",0x11:"de_imm"}
def gitblob(b):return sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def walk(b,lens,root=0x100,header=True):
    q=deque([root]);seen={};owners={};conflicts=set();stops=Counter();hits=Counter()
    def allowed(a):return 0<=a<len(b) and (not header or not 0x104<=a<0x150)
    while q:
        a=q.popleft()
        if a in seen:continue
        if not allowed(a):stops["outside_or_header"]+=1;continue
        op=b[a];n=lens[op]
        if not all(allowed(i) for i in range(a,a+n)):
            stops["truncated_or_header"]+=1;continue
        seen[a]=n
        for i in range(a,a+n):
            if i in owners and owners[i]!=a:conflicts.update((a,owners[i]))
            else:owners[i]=a
        if op in ILLEGAL:stops["illegal"]+=1;continue
        if op in (0xc9,0xd9,0xe9,0x10,0x76):
            stops[{0xc9:"ret",0xd9:"reti",0xe9:"indirect_jp",0x10:"stop",0x76:"halt"}[op]]+=1
            continue
        if op in RETC:stops["conditional_return"]+=1
        if op in OPS:
            imm=b[a+1]|(b[a+2]<<8);hits[a,imm,OPS[op]]+=1
        nxt=a+n
        if op in JP|CALL:
            q.append(b[a+1]|(b[a+2]<<8))
            if op==0xc3:continue
        elif op in JR:
            delta=b[a+1] if b[a+1]<128 else b[a+1]-256
            q.append((nxt+delta)&65535)
            if op==0x18:continue
        elif op in RST:q.append(op&0x38)
        q.append(nxt)
    # Conflicts are excluded from evidence counts; descendants may still be
    # speculative, therefore entire graph remains overapproximation.
    counts=Counter()
    for a,imm,kind in hits:
        if a not in conflicts and 0xa000<=imm<=0xbfff:counts[imm,kind]+=1
    return seen,conflicts,stops,counts
def tests(lens):
    # JP skip data, CALL reaches direct read, conditional branch, return.
    b=bytearray(64)
    b[:3]=bytes([0xc3,10,0])
    b[3:6]=bytes([0xea,0,0xbd]) # unreachable signature
    b[10:13]=bytes([0xcd,24,0])
    b[13:15]=bytes([0x20,3]);b[15:18]=bytes([0xea,0,0xbe]);b[18]=0xc9
    b[24:27]=bytes([0xfa,0,0xbe]);b[27]=0xc9
    s,c,t,h=walk(b,lens,0,False)
    assert 3 not in s and not c and h[0xbe00,"read"]==1 and h[0xbe00,"write"]==1
    assert not h[0xbd00,"write"]
    # Conditional jump into operand deliberately flags conflicting decode.
    b=bytes([0x20,1,0x21,0x00,0xbe,0xc9])
    s,c,t,h=walk(b,lens,0,False);assert c
    # Truncated and indirect stops.
    assert walk(bytes([0xc3,0x00]),lens,0,False)[2]["truncated_or_header"]==1
    assert walk(bytes([0xe9]),lens,0,False)[2]["indirect_jp"]==1
    print("R08_KAICO_CFG_SELFTEST_PASS")
def main():
    table=Path(sys.argv[1]).read_bytes()
    assert gitblob(table)=="6d5e4f309252ce6fa6b0716738ffdd5a1501747d"
    full=json.loads(table);d=full["unprefixed"];assert len(d)==256
    lens=[d[f"0x{i:02X}"]["bytes"] for i in range(256)]
    assert all(n in (1,2,3) for n in lens) and lens[0xcb]==1
    assert len(full["cbprefixed"])==256 and all(v["bytes"]==2 for v in full["cbprefixed"].values())
    lens[0xcb]=2
    assert all(lens[x]==3 for x in JP|CALL|set(OPS))
    assert all(lens[x]==2 for x in JR)
    tests(lens)
    prior=runpy.run_path(str(Path(__file__).with_name("chr_r06_kaico_inventory.py")))
    data=prior["data"];assert len(data)==25753 and sha256(data).hexdigest()==ARCHIVE_SHA
    with ZipFile(BytesIO(data)) as z:
        i=z.getinfo("EDGB/GBOS.GB");assert i.file_size==32768
        with z.open(i) as f:b=f.read(32769)
    assert len(b)==32768 and sha256(b).hexdigest()==OS_SHA
    print("R08_KAICO_CFG_HASH_GATE_PASS",OS_SHA)
    seen,conflicts,stops,hits=walk(b,lens)
    print("R08_KAICO_CFG_COVERAGE instructions",len(seen),"conflicting_starts",len(conflicts),
          "unique_marked_bytes",len({i for a,n in seen.items() for i in range(a,a+n)}))
    print("R08_KAICO_CFG_STOPS",sorted(stops.items()))
    raw=scan(b)
    for a in sorted(set(X_REGS)|{0xa000,0xbe00,0xbe80,0xbf00,0xbf80}):
        print(f"R08_KAICO_CFG_CANDIDATE {a:04X} aligned_read={hits[a,'read']} aligned_write={hits[a,'write']} aligned_pointer_loads={sum(hits[a,k] for k in ('hl_imm','bc_imm','de_imm'))} raw_read={raw[a,'absolute_read_shape']} raw_write={raw[a,'absolute_write_shape']}")
    print("R08_KAICO_CFG_PASS_NOT_REGISTER_MAP")
if __name__=="__main__":main()
