import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import build_r95 as b

class BuildTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)

    def test_manifest(self):
        self.assertEqual(len(b.M["fpga_files"]), 91)
        self.assertEqual(len({r["path"] for r in b.M["fpga_files"]}), 91)
        self.assertEqual(len(b.build_readonly.PINS), 34)
        self.assertEqual(len(b.M["overlay_sha256"]), 3)

    def test_git_blob(self):
        p = self.root/"test"
        p.write_bytes(b"hello\n")
        self.assertEqual(b.blob_id(p), hashlib.sha1(b"blob 6\0hello\n").hexdigest())

    def test_inputs_changed_fail_before_build(self):
        with self.assertRaisesRegex(RuntimeError, "Pinned input differs"):
            b.verify_inputs(self.root)

    def test_gowin_exact_fingerprint(self):
        p = self.root/"gw_sh.exe"
        p.write_bytes(b"test only")
        with self.assertRaisesRegex(RuntimeError, "differs"):
            b.resolve_gowin(p)
        with patch.dict(b.M, gowin_sha256=b.sha(p)):
            self.assertEqual(b.resolve_gowin(p), p.resolve())

    def test_commands_are_build_only(self):
        self.assertEqual(b.fpga_command("gw_sh.exe"), ["gw_sh.exe", "build.tcl"])
        args = b.mcu_command("python.exe", "idf.py")
        self.assertEqual(args[-1], "build")
        self.assertIn("SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.usbcart", args)
        self.assertNotIn("flash", args)
        self.assertNotIn("monitor", args)

    def test_source_mismatch_refused(self):
        responses = ["", "", "", "", "bad", b.M["tree"], b.M["mister_tree"], ""]
        with patch.object(b, "run_logged", side_effect=responses):
            with self.assertRaisesRegex(RuntimeError, "identity"):
                b.git_source("git", self.root/"src", self.root)

    def test_source_verified_mock_sequence(self):
        responses = ["", "", "", "", b.REV, b.M["tree"], b.M["mister_tree"], ""]
        with patch.object(b, "run_logged", side_effect=responses) as runner:
            b.git_source("git", self.root/"src", self.root)
        calls = [c.args[0] for c in runner.call_args_list]
        self.assertEqual(calls[2][1:], ["fetch", "--no-tags", "--depth=1", b.REMOTE, b.REV])
        self.assertEqual(calls[3][1:], ["checkout", "--quiet", "--detach", b.REV])

    def test_fpga_output_requires_reports(self):
        p = self.root/"fpga/esp32t/impl/pnr"
        p.mkdir(parents=True)
        for file in ("evt1_x2.fs", "evt1_x2.bin"):
            (p/file).write_bytes(b"fixture only")
        with self.assertRaisesRegex(RuntimeError, "timing report"):
            b.outputs(self.root, "fpga")
        (p/"evt1_x2.tr.html").write_text("fixture")
        a, r = b.outputs(self.root, "fpga")
        self.assertEqual((len(a),len(r)), (2,1))

    def test_missing_mcu_output(self):
        with self.assertRaisesRegex(RuntimeError, "Missing or empty"):
            b.outputs(self.root, "mcu")

    def test_usb_only_configuration(self):
        p = self.root/"sdkconfig"
        good = 'CONFIG_NW_CARTFLASH=y\nCONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions.csv"\n'
        p.write_text(good)
        b.verify_sdkconfig(p)
        for flag in ("CARTFLASH_WIFI","AIRDROP","OTA_TEST_NO_CONFIRM","CARTFLASH_GBT","DL_BENCH"):
            p.write_text(good + "CONFIG_NW_"+flag+"=y\n")
            with self.assertRaisesRegex(RuntimeError, "Unexpected USB-only"):
                b.verify_sdkconfig(p)
        p.write_text(good.replace("partitions.csv","partitions_ota.csv"))
        with self.assertRaisesRegex(RuntimeError, "partition"):
            b.verify_sdkconfig(p)

    @unittest.skipUnless(os.getenv("R94_PINNED_SOURCE"), "Pinned R94 inputs unavailable")
    def test_actual_overlay_matches_native_test_hashes(self):
        source = Path(os.environ["R94_PINNED_SOURCE"])
        for name in b.M["overlay_sha256"]:
            target = self.root/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source/name,target)
        self.assertEqual(b.apply_overlay(self.root), b.M["overlay_sha256"])
        for name, expected in b.M["overlay_sha256"].items():
            self.assertEqual(b.sha(self.root/name), expected)
            self.assertNotEqual(b.sha(source/name), expected)

if __name__ == "__main__":
    unittest.main()
