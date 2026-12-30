"""Negative fixtures only; no hardware calls."""
import pathlib
import shutil
import tempfile
import unittest
from audit_manifest import audit

ROOT = pathlib.Path(__file__).resolve().parents[1] / "r60_fpga"

class ManifestAudit(unittest.TestCase):
    def check_mutation(self, fn):
        with tempfile.TemporaryDirectory() as d:
            dst = pathlib.Path(d) / "input"
            shutil.copytree(ROOT, dst)
            fn(dst)
            with self.assertRaises(AssertionError):
                audit(dst)

    def test_baseline(self):
        result = audit(ROOT)
        self.assertEqual(result["files"], 87)
        self.assertEqual(result["options"], 54)
        self.assertFalse(result["synthesis_performed"])
        self.assertFalse(result["device_calls"])

    def test_tcl_pin(self):
        def mutate(r):
            with (r / "esp32t/build.tcl").open("a") as f:
                f.write("\n# altered\n")
        self.check_mutation(mutate)

    def test_trace_device(self):
        self.check_mutation(lambda r: self.replace(r, "DEVICE|GW5A-EV25UG256CC1/I0", "DEVICE|GW5A-EV25UG121CC1/I0"))

    def test_trace_option(self):
        self.check_mutation(lambda r: self.replace(r, "OPTION|-use_jtag_as_gpio|0", "OPTION|-use_jtag_as_gpio|1"))

    def test_missing_manifest_entry(self):
        self.check_mutation(lambda r: self.replace(r, "ADDFILE|-type|verilog|src/Gameboy_MiSTer/rtl/hdma.v\n", ""))

    def test_extra_run(self):
        self.check_mutation(lambda r: self.replace(r, "RUN|all", "RUN|all\nRUN|all"))

    def test_missing_upstream_entry(self):
        self.check_mutation(lambda r: self.replace(r, "esp32t/src/board/evt1_x2/evt1_x2.cst", "esp32t/src/board/evt1_x2/missing.cst", "upstream.json"))

    def test_wrong_tree_blob_same_paths(self):
        self.check_mutation(lambda r: self.replace(r, "5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c", "0000000000000000000000000000000000000000", "upstream.json"))

    def test_truncated_tree(self):
        self.check_mutation(lambda r: self.replace(r, '"truncated":false', '"truncated":true', "submodule.json"))

    @staticmethod
    def replace(root, old, new, name="mock_gowin.log"):
        f = root / name
        t = f.read_text()
        assert old in t
        f.write_text(t.replace(old, new))

if __name__ == "__main__":
    unittest.main(verbosity=2)
