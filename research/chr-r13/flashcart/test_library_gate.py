import unittest
from chr_r06_fat32_model import FixtureMedia, make_volume, START, RESERVED, FAT, modify
from library_gate import Library,FIXTURE_ID
from hashlib import sha256
import struct

def fixture(mbr=True):
    cap,sectors=make_volume(mbr)
    root=(START if mbr else 0)+RESERVED+2*FAT
    data=bytearray(512)
    items=[(b"PIXGB   GB ",32768,0x20),(b"PIXGBC  GBC",32768,0x20),
           (b"PIXSMS  SMS",32768,0x20),(b"PIXNES  NES",24592,0x20),
           (b"SAVE    SAV",8192,0x20),(b"EDGB       ",0,0x10),
           (b"README  TXT",16,0x20),(b"EMPTY   GB ",0,0x20)]
    for i,(name,size,attr) in enumerate(items):
        off=i*32; assert len(name)==11
        data[off:off+11]=name; data[off+11]=attr
        struct.pack_into("<H",data,off+26,3+i)
        struct.pack_into("<I",data,off+28,size)
    sectors[root]=bytes(data)
    return cap,sectors,root

class Tests(unittest.TestCase):
    def start(self):
        l=Library();l.observe(True,FIXTURE_ID);self.assertTrue(l.allow_fixture_session())
        t=l.begin();self.assertIsNotNone(t);return l,t

    def test_list(self):
        for mbr in (True,False):
            with self.subTest(mbr=mbr):
                cap,s,_=fixture(mbr); l,t=self.start();m=FixtureMedia(cap,s)
                self.assertTrue(l.complete(t,m,"mbr" if mbr else "superfloppy"))
                self.assertEqual([r.alias for r in l.entries],["PIXGB.GB","PIXGBC.GBC","PIXNES.NES","PIXSMS.SMS"])
                self.assertEqual([r.system for r in l.entries],["GB","GBC","NES","SMS"])
                self.assertEqual(len(m.reads),5 if mbr else 4)
                print("FIXTURE_LIST", "MBR" if mbr else "SUPERFLOPPY",[(r.alias,r.system,r.size) for r in l.entries],
                      "READ_PAIRS",len(m.reads),flush=True)

    def test_unknown_native(self):
        for hint in (None,"Kaico","KY Technology",sha256(b"not an independently measured Kaico").hexdigest()):
            l=Library();l.observe(True,hint);self.assertFalse(l.allow_fixture_session());self.assertIsNone(l.begin())
            self.assertEqual(l.status,"CARTRIDGE DETECTED - NATIVE MODE")
        self.assertEqual(l.entries,())

    def test_consent_and_duplicate(self):
        l=Library();l.observe(True,FIXTURE_ID);self.assertIsNone(l.begin())
        self.assertTrue(l.allow_fixture_session());self.assertIsNotNone(l.begin());self.assertIsNone(l.begin())

    def test_removal_reinsertion_stale_ticket(self):
        cap,s,_=fixture();l,t=self.start();m=FixtureMedia(cap,s)
        l.observe(False);self.assertEqual(l.entries,())
        l.observe(True,FIXTURE_ID);self.assertTrue(l.allow_fixture_session());new=l.begin()
        self.assertNotEqual(t,new);self.assertFalse(l.complete(t,m,"mbr"));self.assertEqual(m.reads,[])
        self.assertTrue(l.complete(new,m,"mbr"))

    def test_game_preserved(self):
        cap,s,_=fixture();l,t=self.start();m=FixtureMedia(cap,s)
        l.observe(True,FIXTURE_ID,game_active=True)
        self.assertFalse(l.complete(t,m,"mbr"));self.assertFalse(l.allow_fixture_session())
        self.assertEqual(m.reads,[]);self.assertEqual(l.status,"NATIVE GAMEPLAY")

    def test_identity_change(self):
        cap,s,_=fixture();l,t=self.start();m=FixtureMedia(cap,s);l.observe(True,"a"*64)
        self.assertFalse(l.complete(t,m,"mbr"));self.assertEqual(m.reads,[])

    def test_pair_drift_atomic_fail(self):
        cap,s,root=fixture();l,t=self.start();m=FixtureMedia(cap,s,{root:bytes(512)})
        self.assertFalse(l.complete(t,m,"mbr"));self.assertEqual(l.entries,());self.assertIsNone(l.begin())

    def test_mirror_failure(self):
        cap,s,_=fixture();modify(s,START+RESERVED+FAT,8,struct.pack("<I",3))
        l,t=self.start();self.assertFalse(l.complete(t,FixtureMedia(cap,s),"mbr"));self.assertEqual(l.entries,())

    def test_replay_and_removal_clear_list(self):
        cap,s,_=fixture();l,t=self.start();m=FixtureMedia(cap,s)
        self.assertTrue(l.complete(t,m,"mbr"));n=len(m.reads)
        self.assertFalse(l.complete(t,m,"mbr"));self.assertEqual(len(m.reads),n)
        l.observe(False);self.assertEqual(l.entries,())

    def test_same_observation_preserves_failure_and_empty(self):
        cap,s,root=fixture();l,t=self.start()
        self.assertFalse(l.complete(t,object(),"mbr"));l.observe(True,FIXTURE_ID)
        self.assertEqual(l.status,"READ FAILED - NATIVE MODE")
        l,t=self.start();s[root]=bytes(512)
        self.assertTrue(l.complete(t,FixtureMedia(cap,s),"mbr"));l.observe(True,FIXTURE_ID)
        self.assertEqual(l.status,"ROM LIBRARY - FIXTURE");self.assertEqual(l.entries,())

    def test_reject_nonfixture(self):
        l,t=self.start();self.assertFalse(l.complete(t,object(),"mbr"));self.assertEqual(l.entries,())

if __name__=="__main__":unittest.main(verbosity=2)
