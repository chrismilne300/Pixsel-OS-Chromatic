#!/usr/bin/env python3
"""Synthetic-only metadata chain audit, not a hardware driver."""
import sys,struct
from dataclasses import dataclass
sys.path.insert(0,sys.argv[1])
import r16_catalogue as base
from chr_r06_fat32_model import FixtureMedia, geometry,next_cluster,u16,u32
from chr_r02_sector_model import ReadFault

def plan(m,kind):
    if type(m) is not FixtureMedia or m.reads: raise ReadFault("fresh fixture only")
    g=geometry(m,kind)
    pending=[("/",g.root,None,0)]
    owners={}; files=set(); entries=[]
    while pending:
        path,c,parent,depth=pending.pop(0)
        if depth>4 or len(entries)>240: raise ReadFault("budget")
        start=c; chain=[]
        while c is not None:
            if c in owners or c in files or len(chain)>=16: raise ReadFault("chain conflict")
            owners[c]=path;chain.append(c)
            c=next_cluster(m,g,c)
        ended=False; names=set(); dots=set()
        for c in chain:
            if ended:break
            first=g.data+(c-2)*g.spc
            if first<g.data or first+g.spc>g.end:raise ReadFault("bounds")
            for lba in range(first,first+g.spc):
                if ended:break
                sec=m.pair(lba)
                for off in range(0,512,32):
                    e=sec[off:off+32]
                    if not e[0]:ended=True;break
                    if e[0]==229 or e[11]==15 or e[11]&8:continue
                    if e[11]&192:raise ReadFault("attribute")
                    name=e[:8].rstrip(b" ");ext=e[8:11].rstrip(b" ")
                    cl=((u16(e,20)&4095)<<16)|u16(e,26)
                    sz=u32(e,28);d=bool(e[11]&16)
                    if name in (b".",b"..") and not ext:
                        expected=start if name==b"." else parent
                        if parent is None or name in dots or not d or sz or (cl!=expected and not(name==b".." and parent==g.root and cl==0)):raise ReadFault("dot")
                        dots.add(name);continue
                    allowed=b"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-$~!#%&'()@^\x60{}"
                    if not name or any(x not in allowed for x in name+ext):raise ReadFault("alias")
                    alias=(name+(b"."+ext if ext else b"")).decode()
                    if alias in names:raise ReadFault("duplicate")
                    names.add(alias)
                    if (sz or d or cl) and not 2<=cl<=g.clusters+1:raise ReadFault("cluster")
                    if sz>g.clusters*g.spc*512 or (d and sz):raise ReadFault("size")
                    entries.append((path+alias,d,sz))
                    if len(entries)>240:raise ReadFault("entries")
                    if d:
                        pending.append((path+alias+"/",cl,start,depth+1))
                    elif cl:
                        if cl in owners:raise ReadFault("file/dir conflict")
                        files.add(cl)
        if parent is not None and dots!={b".",b".."}:raise ReadFault("missing dots")
        if sum(d for _,d,_ in entries)>=16:raise ReadFault("directories")
    return entries,sorted(set(m.reads)),len(m.reads)

def alter(s,lba,off,word):
    b=bytearray(s[lba]);b[off:off+len(word)]=word;s[lba]=bytes(b)

def run():
    base.verify_pins()
    good=0;bad=0
    for mbr in (True,False):
        cap,s,m=base.make(32,mbr)
        rows,lbas,pairs=plan(FixtureMedia(cap,s),"mbr" if mbr else "superfloppy")
        assert ("/GB/NESTED/TEST2.GB",False,32768) in rows
        assert ("/GB/LONGNA~1.GBC",False,65536) in rows
        assert ("/GBC/COLOUR.GBC",False,32768) in rows
        assert set(lbas)==set(s)
        print("PASS",mbr,"entries",len(rows),"unique",len(lbas),"pair reads",pairs,"LBAs",lbas);good+=1
    def fail(label,mut=lambda s,m:None,second=lambda s,m:None,cycle=False):
        nonlocal bad
        cap,s,m=base.make(32,True,cycle)
        mut(s,m)
        try:plan(FixtureMedia(cap,s,second(s,m)),"mbr")
        except ReadFault as e:print("REJECT",label,str(e));bad+=1
        else:raise AssertionError(label)
    fail("loop",cycle=True)
    fail("mirror",lambda s,m:alter(s,m["fat2"],12,b"\x00"))
    fail("pair drift",second=lambda s,m:{m["fault_lba"]:bytes(512)})
    fail("duplicate directory",lambda s,m:alter(s,m["root"],9*32+26,b"\x03\x00"))
    fail("file/dir",lambda s,m:alter(s,m["root"],3*32+26,b"\x03\x00"))
    fail("bad dot",lambda s,m:alter(s,m["fault_lba"],26,b"\x02\x00"))
    fail("missing directory",lambda s,m:s.pop(m["fault_lba"]))
    def late(s,m):
        for lba in (m["fat1"],m["fat2"]):alter(s,lba,16,struct.pack("<I",4))
    fail("cycle after end marker",late)
    cap,s,m=base.make(32,True)
    old=m["fault_lba"];new=m["data"]+126
    alter(s,m["root"],9*32+26,struct.pack("<H",128))
    alter(s,old,26,struct.pack("<H",128));s[new]=s.pop(old)
    s[m["fat1"]+1]=s[m["fat2"]+1]=struct.pack("<I",0xfffffff)+bytes(508)
    rows,lbas,pairs=plan(FixtureMedia(cap,s),"mbr")
    assert m["fat2"]+1 in lbas and new in lbas
    good+=1;print("PASS non-first FAT sector",lbas)
    s[m["fat2"]+1]=bytes(512)
    try:plan(FixtureMedia(cap,s),"mbr")
    except ReadFault as e:bad+=1;print("REJECT non-first mirror",e)
    else:raise AssertionError("mirror accepted")
    print("TOTAL",good,"positive",bad,"rejections")
if __name__=="__main__":run()
