#!/usr/bin/env python3
"""Offline integration: self-generated disposable regular image only.
No user paths, mounts, devices, serial ports or cartridge interface.
Writes only a private temporary host directory; R09 reads in-memory copies.
"""
import os
import stat
import subprocess
import tempfile
from dataclasses import asdict
from hashlib import sha256, file_digest
from pathlib import Path
import json
import sys
from chr_r06_fat32_model import FixtureMedia, geometry, ReadFault, SECTOR
from chr_r09_file_digest import ORIGINAL, EXPECTED_SHA, verify_test_file

SIZE = 64 * 1024 * 1024

def run(*args):
    subprocess.run(args, check=True)

def open_image(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    if not stat.S_ISREG(os.fstat(fd).st_mode) or os.fstat(fd).st_size != SIZE:
        os.close(fd)
        raise RuntimeError("expected self-created 64 MiB regular fixture")
    return os.fdopen(fd, "rb")

def image_hash(path):
    with open_image(path) as f:
        return file_digest(f, "sha256").hexdigest()

def snapshot(path):
    with open_image(path) as f:
        boot = f.read(SECTOR)
        g = geometry(FixtureMedia(SIZE//SECTOR, {0:boot}), "superfloppy")
        # Only the blank image's first 128 data clusters are in scope.
        # If allocation is outside the prefix, R06 fails closed.
        bound = g.data + 128 * g.spc
        if not 0 < bound <= min(g.end, 8192):
            raise RuntimeError("fixture prefix exceeds 4 MiB limit")
        f.seek(0)
        raw = f.read(bound * SECTOR)
        if len(raw) != bound * SECTOR:
            raise RuntimeError("short image read")
        return g, {i:raw[i*SECTOR:(i+1)*SECTOR] for i in range(bound)}

def main():
    if len(sys.argv) != 1:
        raise SystemExit("No paths or other arguments accepted.")
    with tempfile.TemporaryDirectory(prefix="chr-r10-fixture-") as tmp:
        folder = Path(tmp)
        image = folder / "fixture.fat"
        original = folder / "PIXSEL.TXT"
        reread = folder / "oracle.txt"
        original.write_bytes(ORIGINAL)
        with image.open("xb") as f:
            f.truncate(SIZE)
        # All filesystem writes are only on this new scratch file.
        run("mkfs.fat", "-F", "32", "-S", "512", "-s", "1", "-R", "32",
            "-f", "2", "-n", "PIXSEL", "-i", "12345678", str(image))
        run("mcopy", "-i", str(image), str(original), "::PIXSEL.TXT")
        before = image_hash(image)
        run("mcopy", "-i", str(image), "::PIXSEL.TXT", str(reread))
        oracle = sha256(reread.read_bytes()).hexdigest()
        assert oracle == EXPECTED_SHA
        g1, a = snapshot(image)
        g2, b = snapshot(image)
        assert g1 == g2 and a == b
        result = verify_test_file(FixtureMedia(SIZE//SECTOR, a, b),
                                  "superfloppy", EXPECTED_SHA)
        assert result.bytes_read == len(ORIGINAL)
        assert result.digest == oracle and result.clusters == 3
        assert result.data_sectors == 3
        try:
            verify_test_file(FixtureMedia(SIZE//SECTOR, a, b),
                             "superfloppy", "0"*64)
        except ReadFault as exc:
            assert str(exc) == "file digest mismatch"
        else:
            raise AssertionError("wrong digest accepted")
        after = image_hash(image)
        assert before == after
        print("R10_EXTERNAL_FAT32_PASS", json.dumps({
            "image_bytes":SIZE, "geometry":asdict(g1), "prefix_sectors":len(a),
            "independent_file_extraction_sha256":oracle,
            "before_sha256":before, "after_sha256":after,
            "receipt":asdict(result), "wrong_digest_rejected":True,
            "physical_device_operations":0
        }, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
