#!/usr/bin/env python3
"""Reproduce selected upstream Shiny Relay X7 tests, fixture-only.

Downloads four pinned text files or accepts an already fetched source-text
directory. Never runs the CLI, scans ports, or connects a physical bridge.
No install, real disk/card path, ROM/firmware download, or cartridge execution.
"""
import argparse
import builtins
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = "twodayslate/shinyrelay"
COMMIT = "f38b41dc689741e7a51eb4917077999e754c0600"
BLOBS = {
    "everdrive_bridge.py": "4857f90f2ab72c5044332ca51e907f638e9b3512",
    "everdrive_fat.py": "a4f229cc0fec3b4b565c34f9fbbb4af9f1e7eddf",
    "everdrive_hardware_check.py": "803d36448ccb28efa5e5e6bbfeafc8677d95e7b3",
    "test_everdrive.py": "f7a3ec4616f98c0cffeb4718c6998a281cd46df4",
}
OMIT = {
    "test_everdrive.FatTests.test_create_long_names_multiple_files_and_external_reader",
    "test_everdrive.FatTests.test_directory_extends_and_long_filename_crosses_sectors",
}

def verified_sources(destination, local):
    for name, expected in BLOBS.items():
        if local is not None:
            b = (local / name).read_bytes()
        else:
            b = subprocess.run(
                ["curl", "-fsSL", "--max-time", "30", "--retry", "2",
                 f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/tools/{name}"],
                capture_output=True, check=True).stdout
        actual = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
        if actual != expected or len(b) > 128 * 1024:
            raise RuntimeError(f"upstream source hash failed: {name}")
        b.decode("utf-8")
        (destination / name).write_bytes(b)
        print("SOURCE_BLOB", name, actual, flush=True)


def run_fixture_tests(source):
    sys.path.insert(0, str(source))
    original_import = builtins.__import__
    def blocked_import(name, *args, **kwargs):
        if name.split(".")[0] in ("serial", "usb", "hid", "bleak"):
            raise AssertionError("Physical hardware library blocked")
        return original_import(name, *args, **kwargs)

    def blocked_console(*args, **kwargs):
        raise AssertionError("Physical Console constructor blocked")

    def walk(s):
        for t in s:
            if isinstance(t, unittest.TestSuite):
                yield from walk(t)
            else:
                yield t

    with patch("builtins.__import__", blocked_import):
        import everdrive_bridge
        import test_everdrive
        import everdrive_hardware_check
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_everdrive)
        names = {x.id() for x in walk(suite)}
        if len(names) != 21 or not OMIT <= names:
            raise RuntimeError("upstream test identities unexpectedly differ")
        for tid in sorted(OMIT):
            print("OMIT external PyFatFS dependency:", tid, flush=True)
        suite = unittest.TestSuite(t for t in walk(suite) if t.id() not in OMIT)
        # __new__ still permits the original mock UART tests. Constructor that
        # enumerates/opens physical serial devices is always denied.
        with patch.object(everdrive_bridge.Console, "__init__", blocked_console):
            result = unittest.TextTestRunner(verbosity=2).run(suite)
        print("PHYSICAL_HARDWARE_API_BLOCKED=1", flush=True)
        print("SELECTED_TESTS", len(names)-len(OMIT), "PASSED",
              result.testsRun-len(result.failures)-len(result.errors),
              "OMITTED_EXTERNAL_PYFATFS", len(OMIT), flush=True)
        if not result.wasSuccessful() or result.testsRun != 19:
            raise RuntimeError("selected upstream test failure")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local-verified-sources", type=Path,
                   help="Only the four optional already fetched source text files; always hash checked")
    a = p.parse_args()
    print("PYTHON", sys.version.split()[0], flush=True)
    print("UPSTREAM", REPO, COMMIT, flush=True)
    with tempfile.TemporaryDirectory(prefix="chr-r12-shinyrelay-") as d:
        destination = Path(d)
        verified_sources(destination, a.local_verified_sources)
        run_fixture_tests(destination)
    print("CHR_R12_SHINYRELAY_FIXTURE_PASS", flush=True)

if __name__ == "__main__":
    main()
