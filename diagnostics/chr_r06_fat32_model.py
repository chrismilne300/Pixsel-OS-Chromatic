#!/usr/bin/env python3
"""Synthetic read-only FAT32 ROOT directory model, using existing CHR-R02 verification.

No file, block-device, USB, cart, serial or radio interface. No FAT writes.
Deliberately narrow: one FAT32 MBR partition or explicit superfloppy, two
mirrored FATs, 512-byte sectors, 8.3 aliases only. Not a mount driver.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct
import unittest
from chr_r02_sector_model import ReadFault, fixture, verify_pair, verified_sector

SECTOR=512
MAX_READ_PAIRS=128
MAX_DIR_CLUSTERS=16

def u16(b,o):return struct.unpack_from("<H",b,o)[0]
def u32(b,o):return struct.unpack_from("<I",b,o)[0]

class FixtureMedia:
    """Sparse synthetic map; explicit capacity, two independent R02 fixtures."""
    def __init__(self,capacity,sectors,second=None):
        if type(capacity) is not int or not 1<=capacity<=2**32:
            raise ReadFault("invalid fixture capacity")
        self.capacity=capacity;self.sectors=dict(sectors)
        self.second={} if second is None else dict(second)
        self.reads=[]
    def pair(self,lba):
        if type(lba) is not int or not 0<=lba<self.capacity:
            raise ReadFault("outside media")
        if len(self.reads)>=MAX_READ_PAIRS:
            raise ReadFault("read budget")
        self.reads.append(lba)
        if lba not in self.sectors:
            raise ReadFault("missing synthetic sector")
        a=self.sectors[lba];b=self.second.get(lba,a)
        if type(a) is not bytes or type(b) is not bytes or len(a)!=SECTOR or len(b)!=SECTOR:
            raise ReadFault("invalid sector fixture")
        f1,f2=fixture(lba,True,a),fixture(lba,True,b)
        digest=verify_pair(lba,True,f1,f2)
        raw=verified_sector(lba,True,f1) # revalidate already obtained fixture, not another I/O
        assert sha256(raw).hexdigest()==digest
        return raw

@dataclass(frozen=True)
class Geometry:
    start:int; end:int; reserved:int; fatsz:int; spc:int; root:int; clusters:int
    @property
    def data(self):return self.start+self.reserved+2*self.fatsz

def geometry(media,kind):
    if type(media) is not FixtureMedia:
        raise ReadFault("synthetic fixture only")
    initial=media.pair(0)
    if initial[-2:]!=b"\x55\xaa":raise ReadFault("bad boot signature")
    if kind=="superfloppy":
        start=0;limit=media.capacity;boot=initial
    elif kind=="mbr":
        entries=[initial[o:o+16] for o in range(446,510,16)]
        used=[e for e in entries if any(e)]
        if len(used)!=1:raise ReadFault("single partition required")
        e=used[0]
        if e[0] not in (0,0x80) or e[4] not in (0x0b,0x0c):
            raise ReadFault("not supported FAT32 partition")
        start,count=u32(e,8),u32(e,12)
        if not start or not count or start+count>media.capacity:raise ReadFault("partition bounds")
        limit=start+count;boot=media.pair(start)
    else:raise ReadFault("explicit fixture format required")
    if boot[-2:]!=b"\x55\xaa" or boot[0] not in (0xeb,0xe9):
        raise ReadFault("not a valid volume boot")
    bps,spc=u16(boot,11),boot[13]
    reserved,fats=u16(boot,14),boot[16]
    total,fatsz=u32(boot,32),u32(boot,36)
    root=u32(boot,44)
    if (bps!=512 or spc not in (1,2,4,8,16,32,64) or not reserved or fats!=2 or
        u16(boot,17)!=0 or u16(boot,19)!=0 or u16(boot,22)!=0 or
        not total or not fatsz or u16(boot,40)!=0 or u16(boot,42)!=0):
        raise ReadFault("unsupported FAT32 geometry or single-active FAT")
    if u32(boot,28)!=start:raise ReadFault("hidden-sector mismatch")
    data=reserved+2*fatsz
    if total<=data or start+total>limit:raise ReadFault("volume bounds")
    clusters=(total-data)//spc
    if not 65525<=clusters<=0x0fffffee or fatsz*SECTOR//4<clusters+2:
        raise ReadFault("FAT32 cluster-count/table bounds")
    if not 2<=root<=clusters+1:raise ReadFault("root cluster")
    return Geometry(start,start+total,reserved,fatsz,spc,root,clusters)

def next_cluster(media,g,cl):
    if not 2<=cl<=g.clusters+1:raise ReadFault("cluster bounds")
    off=cl*4;sector=off//512
    if sector>=g.fatsz:raise ReadFault("FAT bounds")
    lba=g.start+g.reserved+sector
    a=media.pair(lba);b=media.pair(lba+g.fatsz)
    # Only the low 28 bits are FAT32 links; entire sector equality here is
    # intentionally conservative for the initial diagnostic.
    if a!=b:raise ReadFault("mirror disagreement")
    value=u32(a,off%512)&0x0fffffff
    if value>=0x0ffffff8:return None
    if not 2<=value<=g.clusters+1:raise ReadFault("invalid/free/reserved/bad cluster")
    return value

@dataclass(frozen=True)
class Entry:
    alias:str; directory:bool; size:int

def root_list(media,kind):
    g=geometry(media,kind)
    results=[];seen=set();cl=g.root
    # Always verify the active chain entry even if directory end marker follows.
    while cl is not None:
        if cl in seen or len(seen)>=MAX_DIR_CLUSTERS:
            raise ReadFault("cycle or cluster budget")
        seen.add(cl)
        following=next_cluster(media,g,cl)
        if following in seen:raise ReadFault("cycle")
        first=g.data+(cl-2)*g.spc
        if first<g.data or first+g.spc>g.end:raise ReadFault("data bounds")
        for lba in range(first,first+g.spc):
            sec=media.pair(lba)
            for off in range(0,512,32):
                e=sec[off:off+32]
                if e[0]==0:return tuple(results)
                if e[0]==0xe5 or e[11]==0x0f or e[11]&8:continue  # deleted, LFN and volume labels
                if e[11]&0xc0:raise ReadFault("reserved attribute")
                name=e[:8].rstrip(b" ");ext=e[8:11].rstrip(b" ")
                # ASCII-safe short aliases only; fail on unsupported characters
                # rather than exposing a potentially misleading directory listing.
                allowed=b"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-$~!#%&'()@^`{}"
                if not name or any(c not in allowed for c in name+ext):
                    raise ReadFault("unsupported short alias")
                c=((u16(e,20)&0x0fff)<<16)|u16(e,26)
                size=u32(e,28);directory=bool(e[11]&0x10)
                if (size or directory) and not 2<=c<=g.clusters+1:
                    raise ReadFault("entry cluster bounds")
                if directory and size:raise ReadFault("directory size")
                if size>g.clusters*g.spc*SECTOR:raise ReadFault("file size outside volume")
                alias=(name+(b"."+ext if ext else b"")).decode("ascii")
                if any(x.alias==alias for x in results):raise ReadFault("duplicate alias")
                results.append(Entry(alias,directory,size))
        cl=following
    return tuple(results)

# Purely invented fixture, not based on any card/user ROM or live drive.
START=2048;RESERVED=32;FAT=600;CLUSTERS=66000;TOTAL=RESERVED+2*FAT+CLUSTERS
def make_volume(mbr=True):
    start=START if mbr else 0
    boot=bytearray(512);boot[:3]=b"\xeb\x58\x90";boot[-2:]=b"\x55\xaa"
    struct.pack_into("<H",boot,11,512);boot[13]=1
    struct.pack_into("<H",boot,14,RESERVED);boot[16]=2;boot[21]=0xf8
    struct.pack_into("<I",boot,28,start);struct.pack_into("<I",boot,32,TOTAL)
    struct.pack_into("<I",boot,36,FAT);struct.pack_into("<I",boot,44,2)
    fat=bytearray(512);struct.pack_into("<III",fat,0,0x0ffffff8,0x0fffffff,0x0fffffff)
    root=bytearray(512)
    root[:11]=b"TEST    GBC";root[11]=0x20
    struct.pack_into("<H",root,26,3);struct.pack_into("<I",root,28,1024)
    root[32:43]=b"EXAMPLES   ";root[43]=0x10;struct.pack_into("<H",root,58,4)
    # First data cluster is root; other file-data sectors deliberately absent.
    data=start+RESERVED+2*FAT
    sectors={start:bytes(boot),start+RESERVED:bytes(fat),start+RESERVED+FAT:bytes(fat),data:bytes(root)}
    if mbr:
        m=bytearray(512);m[-2:]=b"\x55\xaa";m[450]=0x0c
        struct.pack_into("<II",m,454,start,TOTAL);sectors[0]=bytes(m)
    return start+TOTAL,sectors

def modify(sectors,lba,off,data):
    b=bytearray(sectors[lba]);b[off:off+len(data)]=data;sectors[lba]=bytes(b)

class Tests(unittest.TestCase):
    def test_mbr(self):
        capacity,s=make_volume();media=FixtureMedia(capacity,s)
        self.assertEqual(root_list(media,"mbr"),(Entry("TEST.GBC",False,1024),Entry("EXAMPLES",True,0)))
        self.assertEqual(set(media.reads),set(s));self.assertEqual(len(media.reads),5)
    def test_superfloppy(self):
        capacity,s=make_volume(False)
        self.assertEqual(len(root_list(FixtureMedia(capacity,s),"superfloppy")),2)
    def test_capacity(self):
        capacity,s=make_volume()
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity-1,s),"mbr")
    def test_pair_disagree(self):
        capacity,s=make_volume();root=START+RESERVED+2*FAT
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s,{root:bytes(512)}),"mbr")
    def test_mirror_disagree(self):
        capacity,s=make_volume();modify(s,START+RESERVED+FAT,8,struct.pack("<I",5))
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"mbr")
    def test_bad_geometries(self):
        for off,data in [(11,b"\x00\x10"),(13,b"\x03"),(16,b"\x01"),(17,b"\x01\x00"),(36,b"\x01\x00\x00\x00"),(40,b"\x80\x00"),(42,b"\x01\x00"),(44,b"\x01\x00\x00\x00")]:
            capacity,s=make_volume();modify(s,START,off,data)
            with self.subTest(off=off),self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"mbr")
    def test_invalid_links(self):
        for value in (0,1,2,0x0ffffff7,0x0ffffff0,CLUSTERS+2):
            capacity,s=make_volume()
            for lba in (START+RESERVED,START+RESERVED+FAT):modify(s,lba,8,struct.pack("<I",value))
            with self.subTest(value=value),self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"mbr")
    def test_cross_cluster(self):
        capacity,s=make_volume();root=START+RESERVED+2*FAT
        for lba in (START+RESERVED,START+RESERVED+FAT):modify(s,lba,8,struct.pack("<II",3,0x0fffffff))
        s[root]=bytes([0xe5])+bytes(31)+(bytes([0xe5])+bytes(31))*15
        s[root+1]=make_volume()[1][root]
        self.assertEqual(len(root_list(FixtureMedia(capacity,s),"mbr")),2)
    def test_bad_entry(self):
        capacity,s=make_volume();root=START+RESERVED+2*FAT
        modify(s,root,26,b"\x01\x00")
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"mbr")
    def test_other_format(self):
        capacity,s=make_volume();modify(s,0,450,b"\x07")
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"mbr")
    def test_bad_short_name(self):
        capacity,s=make_volume();root=START+RESERVED+2*FAT
        modify(s,root,0,b"/")
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"mbr")
    def test_duplicate(self):
        capacity,s=make_volume();root=START+RESERVED+2*FAT
        modify(s,root,32,s[root][:32])
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"mbr")
    def test_deleted_lfn_label(self):
        capacity,s=make_volume();root=START+RESERVED+2*FAT
        record=s[root][:32]
        s[root]=bytes([0xe5])+bytes(31)+bytes([0x41])+bytes(10)+bytes([0xf])+bytes(20)+b"VOLUMELABEL"+bytes([8])+bytes(20)+record+bytes(384)
        self.assertEqual(root_list(FixtureMedia(capacity,s),"mbr"),(Entry("TEST.GBC",False,1024),))
    def test_kind_required(self):
        capacity,s=make_volume()
        with self.assertRaises(ReadFault):root_list(FixtureMedia(capacity,s),"auto")
    def test_budget(self):
        capacity,s=make_volume();m=FixtureMedia(capacity,s);m.reads=[0]*MAX_READ_PAIRS
        with self.assertRaises(ReadFault):root_list(m,"mbr")

if __name__=="__main__":unittest.main(verbosity=2)
