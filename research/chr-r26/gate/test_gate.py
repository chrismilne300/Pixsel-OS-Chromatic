import unittest
from zlib import crc32
from gate import VerifiedProvider, reference_digest

REF = bytes(i & 0xff for i in range(512))
MAP = {0: REF, 5: bytes(reversed(REF))}
CAP = 9

def mutate(s):
    return bytes([s[0] ^ 1]) + s[1:]

def same_crc_diff(s):
    # Find a nonzero dependency among 33 linear CRC32 differentials.
    basis = {}
    for bit in range(33):
        b = bytearray(s)
        b[bit // 8] ^= 1 << bit % 8
        value = crc32(b) ^ crc32(s)
        mask = 1 << bit
        while value:
            pivot = value.bit_length() - 1
            if pivot not in basis:
                basis[pivot] = value, mask
                break
            v, m = basis[pivot]
            value ^= v
            mask ^= m
        if not value:
            c = bytearray(s)
            for i in range(33):
                if mask & (1 << i):
                    c[i // 8] ^= 1 << i % 8
            return bytes(c)
    raise AssertionError("33 vectors in GF(2)^32 cannot be independent")

class GateTest(unittest.TestCase):
    def test_good_pair_repeated_not_cached(self):
        calls = []
        def read(lba):
            calls.append(lba)
            return MAP[lba]
        g = VerifiedProvider(read, MAP, CAP)
        self.assertEqual(g(0), REF)
        self.assertEqual(g(0), REF)
        self.assertEqual(g(5), MAP[5])
        self.assertEqual(calls, [0,0,0,0,5,5])
        self.assertTrue(g.clean)
        self.assertEqual((g.requests,g.attempts,g.accepted),(3,6,3))
        self.assertEqual([r["returned_bytes"] for r in g.records],[512]*3)

    def test_pair_mismatch(self):
        vals = iter([REF, mutate(REF), REF, REF])
        g = VerifiedProvider(lambda _: next(vals), MAP, CAP)
        self.assertIsNone(g(0)); self.assertEqual(g.fault, "paired-byte-mismatch")
        self.assertIsNone(g(5)); self.assertEqual(g.attempts, 2)

    def test_identical_bad_pair(self):
        g = VerifiedProvider(lambda _: mutate(REF), MAP, CAP)
        self.assertIsNone(g(0)); self.assertEqual(g.fault, "reference-crc32-mismatch")
        self.assertEqual(g.accepted,0); self.assertEqual(g.attempts,2)

    def test_crc_collision_still_blocked(self):
        s = same_crc_diff(REF)
        self.assertNotEqual(s, REF); self.assertEqual(crc32(s),crc32(REF))
        g = VerifiedProvider(lambda _: s, MAP, CAP)
        self.assertIsNone(g(0)); self.assertEqual(g.fault, "full-byte-mismatch")
        self.assertEqual(g.attempts,2)

    def test_transport_bad_returns_sticky(self):
        for item, reason in [(None,"transport-failed"),(b"","invalid-transport-sector"),
                             (bytearray(REF),"invalid-transport-sector"),
                             ("not a sector","invalid-transport-sector")]:
            with self.subTest(item=type(item).__name__):
                g = VerifiedProvider(lambda _: item,MAP,CAP)
                self.assertIsNone(g(0)); self.assertEqual(g.fault, reason)
                self.assertIsNone(g(5)); self.assertEqual(g.attempts,1)

    def test_transport_exception(self):
        def broken(_): raise IOError("mock failure")
        g=VerifiedProvider(broken,MAP,CAP)
        self.assertIsNone(g(0));self.assertEqual(g.fault,"transport-exception")
        self.assertIsNone(g(0));self.assertEqual(g.attempts,1)

    def test_bad_second_copy(self):
        vals = iter([REF, None])
        g=VerifiedProvider(lambda _:next(vals),MAP,CAP)
        self.assertIsNone(g(0));self.assertEqual(g.fault,"transport-failed")
        self.assertEqual(g.attempts,2);self.assertEqual(g.accepted,0)

    def test_denied_lba_no_io(self):
        for lba,reason in [(True,"invalid-lba"),(-1,"invalid-lba"),
                           (CAP,"invalid-lba"),(1,"outside-reference-allowlist")]:
            with self.subTest(lba=lba):
                g=VerifiedProvider(lambda _:REF,MAP,CAP)
                self.assertIsNone(g(lba));self.assertEqual(g.fault,reason)
                self.assertIsNone(g(0));self.assertEqual(g.attempts,0)

    def test_budget_reserves_pair(self):
        g=VerifiedProvider(lambda _:REF,MAP,CAP,max_reads=3)
        self.assertEqual(g(0),REF)
        self.assertIsNone(g(0));self.assertEqual(g.fault,"raw-read-budget")
        self.assertEqual(g.attempts,2)

    def test_pin_and_immutable_copy(self):
        src=dict(MAP)
        dig=reference_digest(src,CAP)
        self.assertEqual(dig,reference_digest(dict(reversed(list(src.items()))),CAP))
        g=VerifiedProvider(lambda _:REF,src,CAP,expected_reference_sha256=dig)
        src[0]=mutate(REF)
        self.assertEqual(g(0),REF)
        self.assertNotEqual(dig,reference_digest(src,CAP))
        self.assertNotEqual(dig,reference_digest(MAP,CAP+1))
        self.assertNotEqual(dig,reference_digest({1:REF,5:MAP[5]},CAP))
        with self.assertRaisesRegex(ValueError,"digest"):
            VerifiedProvider(lambda _:REF,src,CAP,expected_reference_sha256=dig)

    def test_invalid_ref_map(self):
        for bad,cap in [({},CAP),({True:REF},CAP),({CAP:REF},CAP),
                        ({0:bytearray(REF)},CAP),({0:b""},CAP),(MAP,0)]:
            with self.subTest(cap=cap):
                with self.assertRaises(ValueError):VerifiedProvider(lambda _:REF,bad,cap)

    def test_terminal_close_new_session(self):
        g=VerifiedProvider(lambda _:REF,MAP,CAP)
        g.invalidate()
        self.assertIsNone(g(0));self.assertEqual(g.attempts,0)
        self.assertEqual(g.fault,"closed")
        self.assertEqual(VerifiedProvider(lambda _:REF,MAP,CAP)(0),REF)

    def test_reentrant_fails_closed(self):
        g=None
        def reenter(lba):
            self.assertIsNone(g(lba))
            return REF
        g=VerifiedProvider(reenter,MAP,CAP)
        self.assertIsNone(g(0));self.assertEqual(g.fault, "reentrant")
        self.assertEqual(g.attempts,1);self.assertEqual(g.accepted,0)

if __name__ == "__main__":
    unittest.main()
