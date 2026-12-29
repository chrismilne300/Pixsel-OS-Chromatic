"""Tests of retrospective evidence integrity and invariant failures."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from trace_gate import audit, read_pinned, PINS, authorize_backend, EvidenceError, evaluate

ROOT = Path(sys.argv.pop(1)) if len(sys.argv)>1 else Path(__file__).parent/"prior"

class GateTest(unittest.TestCase):
    def setUp(self):
        self.d=[read_pinned(ROOT,n) for n in PINS]
    def rejects(self,index,mutate):
        d=copy.deepcopy(self.d); mutate(d[index])
        with self.assertRaises(EvidenceError): audit(*d)
    def test_exact_receipts(self):
        report=evaluate(ROOT)
        self.assertEqual(report['modeled_lifecycle']['successful_reads'],18)
        self.assertFalse(report['physical_read_allowed'])
    def test_all_hardware_labels_denied(self):
        for s in ('live','physical','hardware','magic_trick','cached','unknown',''):
            with self.subTest(s=s), self.assertRaises(EvidenceError): authorize_backend(s)
        self.assertEqual(authorize_backend("fixture"),"fixture_only")
    def test_capture_mismatch(self):
        self.rejects(0, lambda x:x.update(capture_sha256="0"*64))
    def test_false_physical(self):
        self.rejects(0, lambda x:x["results"][0].update(physical_access=True))
    def test_missing_entry(self):
        self.rejects(0,lambda x:x["results"].pop())
    def test_game_mode_as_sd_mode(self):
        self.rejects(0,lambda x:x["results"][3]["modeled_selector_stores"][0].__setitem__(1,2))
    def test_warm_not_hardware_proof(self):
        self.rejects(4,lambda x:x.update(physical_decode_proven=True))
    def test_overlay_byte_count(self):
        self.rejects(0,lambda x:x["results"][2].update(modeled_logical_rom_writes=0))
    def test_new_cfg_entry(self):
        self.rejects(1,lambda x:x["direct_out_of_rom_transfers"].append(["0x1","0xc500","0xc3"]))
    def test_mismatched_sector(self):
        self.rejects(2,lambda x:x["results"][0]["commands"][0].update(arg=1))
    def test_truncated_sector(self):
        self.rejects(2,lambda x:x["results"][0].update(copy_writes=511))
    def test_timeout_payload_blocked(self):
        self.rejects(2,lambda x:x["results"][2].update(copy_writes=1))
    def test_sticky_reset_without_restart(self):
        self.rejects(3,lambda x:x["results"][2]["records"][1].update(sticky=0))
    def test_close_reorder(self):
        self.rejects(3,lambda x:x["results"][0]["records"][2]["commands"].reverse())
    def test_unexpected_bus_command(self):
        self.rejects(3,lambda x:x["results"][0]["records"][0]["commands"][0].update(cmd=89))
    def test_cart_write_claim(self):
        self.rejects(3,lambda x:x["results"][0]["records"][0].update(effective_cart_writes=1))
    def test_relocation_not_bus_write_free(self):
        self.rejects(5,lambda x:x.update(success_cart_attempts_after=0))
    def test_modified_pinned_file(self):
        with tempfile.TemporaryDirectory() as t:
            name=next(iter(PINS)); (Path(t)/name).write_bytes((ROOT/name).read_bytes()+b' ')
            with self.assertRaises(EvidenceError):read_pinned(Path(t),name)

if __name__=="__main__": unittest.main(verbosity=2)
