"""Host-only R16 regression. A vendor archive/static OS fingerprint is not hardware identity.
Reuse unmodified R13 Library gate. No device operations or real media access."""
import sys, unittest
from pathlib import Path
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
from library_gate import Library,FIXTURE_ID
from test_library_gate import fixture
from chr_r06_fat32_model import FixtureMedia
ARCHIVE='c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455'
OS='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
class R16(unittest.TestCase):
    def test_vendor_hashes_are_not_a_cart_profile(self):
        for hint in (ARCHIVE,OS,sha256(b'KY Technology CPLD/BIOS/OS 1').hexdigest(),sha256(b'BE00 BF00 BF80').hexdigest(),'Kaico',None):
            with self.subTest(hint=hint):
                lib=Library();lib.observe(True,hint)
                self.assertFalse(lib.allow_fixture_session())
                self.assertIsNone(lib.begin())
                self.assertFalse(lib.complete(None,object(),'mbr'))
                self.assertEqual(lib.entries,())
                self.assertEqual(lib.status,'CARTRIDGE DETECTED - NATIVE MODE')
        print('R16_VENDOR_HASH_NATIVE_MODE_PASS 6 cases')
    def test_fixture_to_unqualified_handoff_discards_catalogue(self):
        lib=Library();lib.observe(True,FIXTURE_ID);self.assertTrue(lib.allow_fixture_session())
        cap,sectors,_=fixture();m=FixtureMedia(cap,sectors);t=lib.begin()
        self.assertTrue(lib.complete(t,m,'mbr'));self.assertTrue(lib.entries)
        reads=len(m.reads)
        lib.observe(True,OS)
        self.assertEqual(lib.entries,())
        self.assertFalse(lib.allow_fixture_session())
        self.assertIsNone(lib.begin())
        self.assertFalse(lib.complete(t,m,'mbr'))
        self.assertEqual(len(m.reads),reads)
        self.assertEqual(lib.status,'CARTRIDGE DETECTED - NATIVE MODE')
        print('R16_STALE_CATALOGUE_DISCARD_PASS')
if __name__=='__main__':unittest.main(verbosity=2)
