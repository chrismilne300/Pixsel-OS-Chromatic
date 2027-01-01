"""Local tests for PS-TEST-01's Python collector (no Windows/hardware needed)."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile

import collect_r96_evidence as collector


class EvidenceCollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.root = self.home / "CHR-R96-fpga-A-test"
        self.root.mkdir()
        self.desktop = self.home / "Desktop"
        self.desktop.mkdir()

    def put(self, relative, contents=b"test evidence\n"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)
        return path

    def test_allowed_paths_checksums_and_exclusions(self):
        allowed = {
            "R96-build-report.json": b'{"status":"BLOCKED"}',
            "R96-config-change.json": b"{}",
            "logs/gowin.log": b"PR0004",
            "logs/git-clean.log": b"",
            "source/fpga/esp32t/impl/pnr/evt1_x2.rpt.html": b"report",
            "source/fpga/esp32t/impl/pnr/evt1_x2.tr": b"timing",
            "source/fpga/esp32t/impl/gwsynthesis/evt1_x2_syn_rsc.xml": b"xml",
        }
        excluded = (
            "logs/credentials.txt", "logs/secret.log", "source/fpga/esp32t/impl/pnr/evt1_x2.bin",
            "source/fpga/esp32t/impl/pnr/evt1_x2.fs", "source/fpga/esp32t/impl/pnr/evt1_x2.v",
            "source/fpga/esp32t/impl/pnr/passwords.txt", "source/fpga/esp32t/impl/pnr/sub/evt1_x2.txt",
            "game.gbc", "game.srm", ".git/config", "source/mcu/settings.json",
        )
        for name, value in allowed.items():
            self.put(name, value)
        for name in excluded:
            self.put(name, b"not evidence")
        before = {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        path, count, missing = collector.collect(self.root, self.desktop)
        self.assertEqual(count, len(allowed))
        self.assertEqual(missing, [])
        self.assertEqual(path.parent, self.desktop)
        self.assertTrue(path.name.startswith("Pixsel_Chromatic_R96_Evidence_"))
        with zipfile.ZipFile(path) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(set(archive.namelist()), set(allowed) | {"R96-evidence-index.json"})
            index = json.loads(archive.read("R96-evidence-index.json"))
            self.assertEqual(index["firmware_included"], False)
            self.assertEqual(index["session"], self.root.name)
            for entry in index["original_files"]:
                want = allowed[entry["path"]]
                self.assertEqual(archive.read(entry["path"]), want)
                self.assertEqual(entry["bytes"], len(want))
                self.assertEqual(entry["sha256"], hashlib.sha256(want).hexdigest())
        after = {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_missing_early_build_evidence(self):
        self.put("R96-build-report.json", b"{}")
        archive, count, missing = collector.collect(self.root, self.desktop)
        self.assertEqual(count, 1)
        self.assertEqual(set(missing), {"logs/", *(d + "/" for d in collector.REPORT_DIRS)})
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(set(json.loads(z.read("R96-evidence-index.json"))["missing_expected"]), set(missing))

    def test_empty_refused(self):
        with self.assertRaises(FileNotFoundError):
            collector.collect(self.root, self.desktop)
        self.assertEqual(list(self.desktop.iterdir()), [])

    def test_reparse_or_symlink_file_refused(self):
        target = self.home / "private.txt"
        target.write_text("not evidence")
        path = self.root / "R96-build-report.json"
        try:
            path.symlink_to(target)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaisesRegex(ValueError, "reparse point/symlink"):
            collector.collect(self.root, self.desktop)
        self.assertEqual(list(self.desktop.iterdir()), [])
        self.assertEqual(target.read_text(), "not evidence")

    def test_symlink_directory_refused(self):
        target = self.home / "private_logs"
        target.mkdir()
        (target / "gowin.log").write_text("not evidence")
        try:
            (self.root / "logs").symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable")
        self.put("R96-build-report.json")
        with self.assertRaisesRegex(ValueError, "reparse point/symlink"):
            collector.collect(self.root, self.desktop)
        self.assertEqual(list(self.desktop.iterdir()), [])

    def test_newest_and_explicit_selection(self):
        recent = self.home / "CHR-R96-fpga-B-newer"
        recent.mkdir()
        old = self.home / "CHR-R95-fpga-not-r96"
        old.mkdir()
        os.utime(self.root, ns=(1, 1))
        os.utime(recent, ns=(2, 2))
        os.utime(old, ns=(3, 3))
        self.assertEqual(collector.newest_session(self.home), recent)
        with self.assertRaises(ValueError):
            collector.collect(old, self.desktop)

    def test_collection_retries_create_distinct_archives(self):
        self.put("R96-build-report.json")
        first, _, _ = collector.collect(self.root, self.desktop)
        second, _, _ = collector.collect(self.root, self.desktop)
        self.assertNotEqual(first, second)
        self.assertEqual(set(self.desktop.iterdir()), {first, second})


if __name__ == "__main__":
    unittest.main()
