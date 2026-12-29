#!/usr/bin/env python3
"""Host-only classification/fixture sector contract; no physical I/O."""
import argparse
import hashlib
from pathlib import Path
import unittest

BLOBS = {
    "mcu/main/cart_link.h":"296a517b7bf7a970ba351f097389f1ced70da3e9",
    "mcu/main/cart_link.c":"01a6bce6563aced5302b4876fee2f5fa5377dcb3",
    "mcu/main/cart_bulk.h":"2feef686aec26ea6f39d25ba880142be9de36eec",
    "mcu/main/cart_bulk.c":"750de0021ed06955f024bdeb113867832241decf",
    "fpga/esp32t/src/rtl/BSP/cart_maintenance_engine.sv":"e141df2106b7e4b4f1b2cc832ada313f7e1ee351",
}

def verify(root):
    for path,expected in BLOBS.items():
        data=(root/path).read_bytes()
        actual=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        if actual!=expected: raise ValueError(f"{path}: unexpected Git blob {actual}")
        print(f"VERIFIED {path} {actual}",flush=True)

def classify(op,address,value,sd_session=False):
    if not 0<=address<=65535 or not 0<=value<=255: return "invalid"
    if op==2:
        if sd_session: return "no-cart"
        return "sequential" if address<=0xfc00 else "wrap"
    if op==6:
        if sd_session: return "internal-sd-event" if value==0x84 else "non-sector"
        if value in (0x82,0x83,0x85) and 0x4000<=address<0x8000 and not address&1023:
            return "writes-nor"
        if value in (0x80,0x81) and 0xa000<=address<0xc000:
            return "writes-ram"
        if 1<=value<=16:
            return "sequential" if address+value*1024<=65536 else "wrap"
        return "non-sector"
    if op in (3,7): return "writes-bus"
    if op in (0,1,4,5): return "control"
    return "invalid"

class FixtureRead:
    """Only explicit host-created in-memory sector maps. No hardware fallback."""
    def __init__(self, *, kind, sector_map, last_lba, epoch):
        if kind!="synthetic-fixture": raise PermissionError("physical backend unavailable")
        if not isinstance(last_lba,int) or not 0<=last_lba<=0xffffffff: raise ValueError("LBA range")
        self._last=last_lba
        self._epoch=epoch
        self._sectors={}
        for lba,sector in sector_map.items():
            if not isinstance(lba,int) or not 0<=lba<=self._last or len(sector)!=512: raise ValueError("sector")
            self._sectors[lba]=bytes(sector)
        self.fixture_reads=0
        self._closed=False
    def close(self): self._closed=True
    def read(self,lba,epoch):
        if self._closed or epoch!=self._epoch: raise PermissionError("stale/closed session")
        if not isinstance(lba,int) or not 0<=lba<=self._last: raise ValueError("LBA range")
        if lba not in self._sectors: raise OSError("sector missing, no fallback")
        self.fixture_reads+=1
        return self._sectors[lba]

class Tests(unittest.TestCase):
    def test_source_ops(self):
        for v in (0x82,0x83,0x85): self.assertEqual(classify(6,0x4000,v),"writes-nor")
        for v in (0x80,0x81): self.assertEqual(classify(6,0xa000,v),"writes-ram")
        for op in (3,7): self.assertEqual(classify(op,0,0),"writes-bus")
        self.assertEqual(classify(6,0,0x84,True),"internal-sd-event")
    def test_normal_reads_are_not_sector(self):
        self.assertEqual(classify(2,0xfc00,0),"sequential")
        self.assertEqual(classify(2,0xfc01,0),"wrap")
        self.assertEqual(classify(2,0,0,True),"no-cart")
        self.assertEqual(classify(6,0xc000,16),"sequential")
        self.assertEqual(classify(6,0xc001,16),"wrap")
        self.assertEqual(classify(6,0,17),"non-sector")
    def test_no_hardware(self):
        for kind in ("kaico","everdrive","magic-trick","serial","usb","sd","unknown",None):
            with self.assertRaises(PermissionError):
                FixtureRead(kind=kind,sector_map={},last_lba=0,epoch=0)
    def test_32bit_lba_exact(self):
        x=FixtureRead(kind="synthetic-fixture",sector_map={0:bytes(512),0xffffffff:bytes([0x11])*512},last_lba=0xffffffff,epoch=17)
        self.assertEqual(x.read(0xffffffff,17),bytes([0x11])*512)
        self.assertEqual(x.read(0,17),bytes(512))
        with self.assertRaises(ValueError): x.read(0x100000000,17)
        with self.assertRaises(OSError): x.read(1,17)
        with self.assertRaises(PermissionError): x.read(0,18)
        x.close()
        with self.assertRaises(PermissionError): x.read(0,17)
        self.assertEqual(x.fixture_reads,2)
    def test_invalid_fixture(self):
        for sectors,last in (({0:b''},0),({0:bytes(513)},0),({2:bytes(512)},1),({-1:bytes(512)},1),({},0x100000000)):
            with self.assertRaises(ValueError): FixtureRead(kind="synthetic-fixture",sector_map=sectors,last_lba=last,epoch=0)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source-root",type=Path);args=p.parse_args()
    if args.source_root: verify(args.source_root)
    unittest.main(argv=["test_contract.py"],verbosity=2)
