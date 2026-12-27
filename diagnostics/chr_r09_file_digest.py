#!/usr/bin/env python3
"""R09 fixture-only SHA-256 of one original synthetic FAT32 file.
Reuses R02 paired-sector validation, R06 geometry, directory and mirrored FAT.
No paths, file handles, devices, serial, mapper or SD commands, persistence.
Not a driver; only the fixed diagnostic alias.
"""
from dataclasses import dataclass
from hashlib import sha256
import struct
import unittest
from chr_r06_fat32_model import (
    ReadFault, FixtureMedia, geometry, root_list, next_cluster, modify,
    make_volume, START, RESERVED, FAT, SECTOR, MAX_DIR_CLUSTERS, MAX_READ_PAIRS,
    u16, u32,
)
ALIAS = "PIXSEL.TXT"
ALIAS_BYTES = b"PIXSEL  TXT"
MAX_BYTES = 4096
MAX_CLUSTERS = 8

@dataclass(frozen=True)
class Receipt:
    bytes_read: int
    digest: str
    clusters: int
    data_sectors: int
    read_pairs: int

def cluster_sector(g, cl):
    if not 2 <= cl <= g.clusters + 1:
        raise ReadFault("cluster bounds")
    lba = g.data + (cl - 2) * g.spc
    if lba < g.data or lba + g.spc > g.end:
        raise ReadFault("cluster data bounds")
    return lba

def root_chain(media, g):
    # R06 root_list may return on end marker. Validate all allocated root
    # links, so a file cannot share a root cluster after that marker.
    seen = set()
    order = []
    cl = g.root
    while cl is not None:
        if cl in seen or len(order) >= MAX_DIR_CLUSTERS:
            raise ReadFault("root cycle or budget")
        seen.add(cl)
        order.append(cl)
        cluster_sector(g, cl)
        cl = next_cluster(media, g, cl)
    return order

def locate_validated_alias(media, g, chain, expected_size):
    # Existing root_list has checked visible aliases, attributes and sizes.
    # Narrow second pass retrieves just the exact alias's storage locator.
    for cl in chain:
        first = cluster_sector(g, cl)
        for lba in range(first, first + g.spc):
            sec = media.pair(lba)
            for off in range(0, SECTOR, 32):
                e = sec[off:off+32]
                if e[0] == 0:
                    raise ReadFault("validated alias not found")
                if e[0] == 0xe5 or e[11] == 0x0f or e[11] & 8:
                    continue
                if e[:11] != ALIAS_BYTES:
                    continue
                if e[11] & (0x10 | 8 | 0xc0) or u32(e,28) != expected_size:
                    raise ReadFault("locator disagrees with directory")
                if u16(e,20) & 0xf000:
                    raise ReadFault("reserved cluster high bits")
                return (u16(e,20) << 16) | u16(e,26)
    raise ReadFault("validated alias not found")

def verify_test_file(media, kind, expected_sha):
    if type(media) is not FixtureMedia or media.reads:
        raise ReadFault("fresh synthetic fixture only")
    if (type(expected_sha) is not str or len(expected_sha) != 64 or
        any(c not in "0123456789abcdef" for c in expected_sha)):
        raise ReadFault("explicit expected SHA-256 required")
    g = geometry(media, kind)
    entries = root_list(media, kind)
    chosen = [e for e in entries if e.alias == ALIAS]
    if len(chosen) != 1 or chosen[0].directory:
        raise ReadFault("diagnostic alias absent or not a file")
    size = chosen[0].size
    if not 1 <= size <= MAX_BYTES:
        raise ReadFault("diagnostic size bound")
    required = (size + SECTOR*g.spc - 1) // (SECTOR*g.spc)
    if not 1 <= required <= MAX_CLUSTERS:
        raise ReadFault("file cluster budget")
    roots = root_chain(media, g)
    cl = locate_validated_alias(media, g, roots, size)
    # Establish exact chain length/EOC, mirrored FAT and disjoint root
    # BEFORE reading file payload sectors. No prefix returned on failure.
    seen = set(roots)
    file_chain = []
    for i in range(required):
        if cl is None or cl in seen:
            raise ReadFault("short chain, loop or root cross-link")
        cluster_sector(g, cl)
        seen.add(cl)
        file_chain.append(cl)
        cl = next_cluster(media, g, cl)
    if cl is not None:
        raise ReadFault("file chains must end exactly at declared size")
    digest = sha256()
    remaining = size
    data_sectors = 0
    for cl in file_chain:
        first = cluster_sector(g, cl)
        for lba in range(first, first + g.spc):
            if not remaining:
                break
            sec = media.pair(lba)
            n = min(remaining, SECTOR)
            digest.update(sec[:n])  # slack excluded
            remaining -= n
            data_sectors += 1
    if remaining:
        raise ReadFault("truncated file")
    actual_sha = digest.hexdigest()
    if actual_sha != expected_sha:
        raise ReadFault("file digest mismatch")
    return Receipt(size, actual_sha, len(file_chain), data_sectors, len(media.reads))

# Generated original diagnostic text; no ROM, save, or user files.
ORIGINAL = (b"Pixsel CHR-R09: original synthetic read-only diagnostic.\n" * 21)[:1103]
EXPECTED_SHA = "a2b9f0ec7402afcbe19ecc5728f692137c91d79e22c13e324c2941e8e18e2e29"
assert sha256(ORIGINAL).hexdigest() == EXPECTED_SHA
def source_fixture(mbr=True):
    cap, s = make_volume(mbr)
    start = START if mbr else 0
    root = start + RESERVED + 2*FAT
    modify(s,root,0,ALIAS_BYTES)
    modify(s,root,28,struct.pack("<I",len(ORIGINAL)))
    # Original R06 second directory preserved. Noncontiguous file 3->7->5.
    for f in (start+RESERVED,start+RESERVED+FAT):
        for cl,nxt in ((3,7),(7,5),(5,0x0fffffff),(4,0x0fffffff)):
            modify(s,f,cl*4,struct.pack("<I",nxt))
    for i,cl in enumerate((3,7,5)):
        part = ORIGINAL[i*SECTOR:(i+1)*SECTOR]
        s[root+cl-2] = part + b"\xa5"*(SECTOR-len(part))
    return cap,s,root

def fat_link(s, cl, nxt):
    for f in (START+RESERVED,START+RESERVED+FAT):
        modify(s,f,cl*4,struct.pack("<I",nxt))

class Tests(unittest.TestCase):
    def read(self, cap, s, second=None, expected=EXPECTED_SHA):
        return verify_test_file(FixtureMedia(cap,s,second), "mbr", expected)
    def test_mbr_fragmented(self):
        cap,s,root = source_fixture()
        m = FixtureMedia(cap,s)
        before = {k:sha256(v).hexdigest() for k,v in s.items()}
        r = verify_test_file(m,"mbr",EXPECTED_SHA)
        self.assertEqual((r.bytes_read,r.digest,r.clusters,r.data_sectors),
                         (1103,EXPECTED_SHA,3,3))
        self.assertEqual(m.reads[-3:],[root+1,root+5,root+3])
        self.assertEqual(before,{k:sha256(v).hexdigest() for k,v in s.items()})
        self.assertEqual(m.sectors,s)
        print("R09_FILE_DIGEST_PASS",r,flush=True)
    def test_superfloppy(self):
        cap,s,_=source_fixture(False)
        self.assertEqual(verify_test_file(FixtureMedia(cap,s),"superfloppy",EXPECTED_SHA).digest,EXPECTED_SHA)
    def test_two_sector_clusters(self):
        cap,s,root=source_fixture()
        total=RESERVED+2*FAT+66000*2
        modify(s,START,13,b"\x02")
        modify(s,START,32,struct.pack("<I",total))
        modify(s,0,458,struct.pack("<I",total))
        cap=START+total
        fat_link(s,3,7);fat_link(s,7,0x0fffffff)
        for lba in (root+1,root+3,root+5):del s[lba]
        for i,lba in enumerate((root+2,root+3,root+10)):
            part=ORIGINAL[i*SECTOR:(i+1)*SECTOR]
            s[lba]=part+bytes(SECTOR-len(part))
        r=self.read(cap,s)
        self.assertEqual((r.bytes_read,r.clusters,r.data_sectors),(1103,2,3))
    def test_target_in_later_root_cluster(self):
        cap,s,root=source_fixture()
        fat_link(s,2,6);fat_link(s,6,0x0fffffff)
        s[root+4]=s[root]
        s[root]=(bytes([0xe5])+bytes(31))*16
        self.assertEqual(self.read(cap,s).digest,EXPECTED_SHA)
    def test_slack_excluded(self):
        cap,s,root=source_fixture()
        modify(s,root+3,1103-1024,b"\x00"*433)
        self.assertEqual(self.read(cap,s).digest,EXPECTED_SHA)
    def test_missing(self):
        cap,s,root=source_fixture();modify(s,root,0,b"M")
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_duplicate(self):
        cap,s,root=source_fixture();modify(s,root,32,s[root][:32])
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_directory(self):
        cap,s,root=source_fixture();modify(s,root,11,b"\x10");modify(s,root,28,bytes(4))
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_size_limits(self):
        for n in (0,MAX_BYTES+1,0xffffffff):
            cap,s,root=source_fixture();modify(s,root,28,struct.pack("<I",n))
            with self.subTest(n=n),self.assertRaises(ReadFault):self.read(cap,s)
    def test_digest(self):
        cap,s,_=source_fixture()
        with self.assertRaises(ReadFault):self.read(cap,s,expected="0"*64)
        with self.assertRaises(ReadFault):self.read(cap,s,expected=None)
    def test_paired_payload_disagreement(self):
        cap,s,root=source_fixture()
        with self.assertRaises(ReadFault):self.read(cap,s,{root+5:bytes(512)})
    def test_agreed_wrong_payload(self):
        cap,s,root=source_fixture();modify(s,root+5,1,b"X")
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_missing_sector(self):
        cap,s,root=source_fixture();del s[root+5]
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_mirror_disagreement(self):
        cap,s,_=source_fixture();modify(s,START+RESERVED+FAT,3*4,struct.pack("<I",6))
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_bad_links(self):
        for cl,nxt in ((3,0),(3,0x0ffffff7),(3,0x0ffffff0),(3,66002),
                        (3,0x0fffffff),(7,3),(5,8),(3,2)):
            cap,s,root=source_fixture();fat_link(s,cl,nxt)
            m=FixtureMedia(cap,s)
            with self.subTest(cl=cl,nxt=nxt),self.assertRaises(ReadFault):
                verify_test_file(m,"mbr",EXPECTED_SHA)
            self.assertFalse(any(lba in m.reads for lba in (root+1,root+3,root+5)))
    def test_hidden_root_chain_crosslink(self):
        cap,s,root=source_fixture();fat_link(s,2,7)
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_hidden_root_chain_cycle(self):
        cap,s,root=source_fixture();fat_link(s,2,6);fat_link(s,6,2)
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_reserved_cluster_high_bits(self):
        cap,s,root=source_fixture();modify(s,root,20,b"\x00\xf0")
        with self.assertRaises(ReadFault):self.read(cap,s)
    def test_fresh_fixture_required(self):
        cap,s,_=source_fixture();m=FixtureMedia(cap,s)
        m.reads=[0]*MAX_READ_PAIRS
        with self.assertRaises(ReadFault):verify_test_file(m,"mbr",EXPECTED_SHA)
        with self.assertRaises(ReadFault):verify_test_file(object(),"mbr",EXPECTED_SHA)
    def test_corrupted_root_pair(self):
        cap,s,root=source_fixture()
        with self.assertRaises(ReadFault):self.read(cap,s,{root:bytes(512)})
    def test_ignored_volume_entry(self):
        cap,s,root=source_fixture()
        original=s[root][:32]
        # A coincidentally identical name in a volume-label record is skipped.
        label=bytearray(original);label[11]=8
        s[root]=bytes(label)+original+bytes(448)
        self.assertEqual(self.read(cap,s).digest,EXPECTED_SHA)

if __name__=="__main__":
    unittest.main(verbosity=2)
