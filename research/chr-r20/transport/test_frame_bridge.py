#!/usr/bin/env python3
"""Use original R19 C provider and R17 C catalogue with original R02 verifier."""
import ctypes as C
import pathlib, sys, unittest

R16 = pathlib.Path(sys.argv[1]).resolve()
LIB = pathlib.Path(sys.argv[2]).resolve()
sys.argv[:] = sys.argv[:1]
sys.path[:0] = [str(R16), str(R16 / "diagnostics")]
from r16_catalogue import make
from frame_transport import FrameReader, FixtureChannel

u8, u16, u32 = C.c_uint8,C.c_uint16,C.c_uint32
U8P = C.POINTER(u8)
Session = C.CFUNCTYPE(u8,C.POINTER(u32),C.POINTER(u16))
Allowed = C.CFUNCTYPE(u8,u32)
Read = C.CFUNCTYPE(u8,u32,U8P)

class Transport(C.Structure):
    _fields_=[("session",Session),("allowed",Allowed),("read_sector",Read)]
class Entry(C.Structure):
    _fields_=[("name",C.c_char*13),("kind",u8),("bytes",u32)]
class Page(C.Structure):
    _fields_=[("entries",Entry*6),("fingerprint",u32),("total",u16),("epoch",u16),
              ("count",u8),("valid",u8),("more",u8)]

lib=C.CDLL(str(LIB))
lib.r19_attach_test.argtypes=[C.POINTER(Transport)]
lib.r19_attach_test.restype=None
lib.r17_catalogue_page.argtypes=[C.c_char_p,u8,C.POINTER(Page)]
lib.r17_catalogue_page.restype=u8
lib.r19_sector_reads.restype=u16
lib.r17_provider_clean.restype=u8
lib.r17_provider_begin.restype=u8
lib.disk_initialize.restype=u8
lib.disk_readp.argtypes=[U8P,u32,u16,u16]
lib.disk_readp.restype=C.c_int

class Bridge:
    def __init__(self, channel):
        self.ch=channel
        self.reader=FrameReader(channel)
        self.errors=[]
        def fn_session(cap,identity):
            try:
                session=self.ch.session()
                if session is None: return 0
                cap[0],identity[0]=session
                return 1
            except Exception as exc:
                self.errors.append(repr(exc));return 0
        def allowed(lba):
            try:return self.ch.allowed(lba)
            except Exception as exc:
                self.errors.append(repr(exc));return 0
        def read(lba,out):
            try:
                block=self.reader.read_sector(lba)
                if block is None:return 0
                C.memmove(out,block,512)
                return 1
            except Exception as exc:
                self.errors.append(repr(exc));return 0
        self.ops=Transport(Session(fn_session),Allowed(allowed),Read(read))
        lib.r19_attach_test(C.byref(self.ops))
    def page(self,path="",index=0):
        p=Page()
        C.memset(C.byref(p),0xab,C.sizeof(p))
        return lib.r17_catalogue_page(path.encode("ascii"),index,C.byref(p)),p
    @staticmethod
    def names(p):
        return [(e.name.decode("ascii"), e.kind) for e in p.entries[:p.count]]

class Tests(unittest.TestCase):
    def setUp(self):
        self.bridge=None
    def tearDown(self):
        lib.r19_attach_test(None)
        if self.bridge:
            self.assertFalse(self.bridge.errors)
            ch=self.bridge.ch
            self.assertFalse(ch.active)
            self.assertEqual(ch.opened,ch.closed)
    def make(self,mbr=False,byte_addressed=False,cycle=False):
        cap,sectors,meta=make(32,mbr,cycle)
        self.bridge=Bridge(FixtureChannel(cap,sectors,meta["fault_lba"],
                             block_addressed=not byte_addressed))
        return self.bridge
    def assert_clean_failure(self, b, path):
        code,p=b.page(path)
        self.assertEqual(code,3)
        self.assertEqual(bytes(p),b"\0"*C.sizeof(p))
        self.assertFalse(lib.r17_provider_clean())
        before=b.ch.opened
        out=(u8*4)(0x5a,0x5a,0x5a,0x5a)
        self.assertNotEqual(lib.disk_readp(out,0,0,4),0)
        self.assertEqual(bytes(out),b"\x5a"*4)
        self.assertEqual(b.ch.opened,before)
    def test_complete_fat32_catalogue_with_pair_and_crc(self):
        for mode in ("superfloppy","mbr","byte-addressed-fixture"):
            with self.subTest(mode=mode):
                b=self.make(mbr=mode=="mbr",byte_addressed=mode=="byte-addressed-fixture")
                rc,p=b.page()
                self.assertEqual(rc,0)
                self.assertTrue(p.valid)
                self.assertEqual(b.names(p),[("PXR15A.GB",2),("OTHER.GBC",2),("GB",1),("GBC",1)])
                self.assertEqual(b.ch.opened,lib.r19_sector_reads())
                self.assertEqual(b.ch.opened,b.ch.closed)
                self.assertTrue(all(v%2==0 for v in b.ch.counts.values()))
                print("CATALOGUE",mode,b.names(p),"independent_pairs",b.ch.opened//2)
                for path,names in (("GB",[("NESTED",1),("DEMO.GB",2),("LONGNA~1.GBC",2)]),
                   ("GB/NESTED",[("TEST2.GB",2)]),("GBC",[("COLOUR.GBC",2)])):
                    rc,p=b.page(path)
                    self.assertEqual(rc,0)
                    self.assertTrue(p.valid)
                    self.assertEqual(b.names(p),names)
    def test_frame_rejection_and_exact_cleanup(self):
        for fault,reason in [
            ("busy","busy timeout"),("r1_timeout","R1 timeout"),
            ("r1_error","rejected or malformed R1"),("wrong_lba","unexpected command or address"),
            ("token","invalid data token"),("token_timeout","data timeout"),
            ("truncated","wrong payload length"),("extra","wrong payload length"),
            ("crc","data CRC mismatch"),("corruption","data CRC mismatch"),
            ("close","cleanup failure"),("open","open refused")]:
            with self.subTest(fault=fault):
                b=self.make()
                b.ch.fault=fault
                self.assert_clean_failure(b,"GBC")
                self.assertEqual(b.reader.faults[reason],1)
                self.assertEqual(b.ch.opened,b.ch.closed)
                self.assertFalse(b.ch.active)
                self.assertEqual(b.ch.counts[b.ch.fault_lba],int(fault!="open"))
                print("FRAME_REJECT",fault,reason,"opened_closed",b.ch.opened)
    def test_independent_valid_frames_disagree(self):
        b=self.make()
        b.ch.fault="drift"
        self.assert_clean_failure(b,"GBC")
        self.assertEqual(b.ch.counts[b.ch.fault_lba],2)
        self.assertFalse(b.reader.faults)
    def test_session_change_or_disconnect(self):
        for fault in ("identity","disconnect"):
            with self.subTest(fault=fault):
                b=self.make()
                b.ch.fault=fault
                self.assert_clean_failure(b,"GBC")
                self.assertEqual(b.ch.counts[b.ch.fault_lba],1)
                self.assertFalse(b.reader.faults)
    def test_metadata_gate_rejects_out_of_range_unlisted_and_bad_slice(self):
        b=self.make()
        self.assertTrue(lib.r17_provider_begin())
        self.assertEqual(lib.disk_initialize(),0)
        dst=(u8*4)(0x5a,0x5a,0x5a,0x5a)
        for lba,offset,count in ((b.ch.capacity,0,4),(b.ch.capacity-1,0,4),
                                 (0,510,4),(0,0,0)):
            self.assertTrue(lib.r17_provider_begin())
            self.assertEqual(lib.disk_initialize(),0)
            self.assertNotEqual(lib.disk_readp(dst,lba,offset,count),0)
            self.assertFalse(lib.r17_provider_clean())
            self.assertEqual(bytes(dst),b"\x5a"*4)
        self.assertEqual(b.ch.opened,0)
    def test_cycle_cannot_expose_rows(self):
        b=self.make(mbr=True,cycle=True)
        code,p=b.page("GB")
        self.assertNotEqual(code,0)
        self.assertEqual(bytes(p),b"\0"*C.sizeof(p))
        self.assertLessEqual(lib.r19_sector_reads(),1024)
    def test_detached_remains_not_ready(self):
        lib.r19_attach_test(None)
        p=Page()
        self.assertEqual(lib.r17_catalogue_page(b"",0,C.byref(p)),1)
        self.assertEqual(bytes(p),b"\0"*C.sizeof(p))

if __name__=="__main__":
    unittest.main(verbosity=2)
