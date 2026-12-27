#!/usr/bin/env python3
"""Extract and exercise exact upstream beta.38 boot functions against fake I/O.
No network, device, firmware, or real ROM access. Provide local source checkout.
"""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

PIN = "2935323deb5567f414a6008047a55f5802814423"
BLOB = "6c5cd256e93bb025a68f5a83ad9f5b3e627a4437"
if len(sys.argv) != 2:
    raise SystemExit("Usage: chr_r12_boot_probe_fixture.py /path/to/beta38/source")
src = Path(sys.argv[1]) / "mcu/main/boot_resume.c"
data = src.read_bytes()
actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
if actual != BLOB:
    raise SystemExit("Wrong source blob")
s = data.decode("utf-8")
names = ["static bool OpenBusHeader(", "static bool MagicTrickHeader(",
         "static esp_err_t CheckPhysicalHeader(", "static esp_err_t CartridgePresent("]
# Exact source pin gate makes brace extraction deterministic. Do not publish extracted source.
sections = []
for name in names:
    i = s.index(name)
    j = s.index("{", i)
    depth = 1
    k = j + 1
    while depth:
        depth += (s[k] == "{") - (s[k] == "}")
        k += 1
    sections.append(s[i:k])
with tempfile.TemporaryDirectory(prefix="chr-r12-fixture-") as folder:
    root = Path(folder)
    (root / "pinned_boot_functions.inc").write_text("\n\n".join(sections))
    exe = root / "boot-fixture"
    print(f"verified {PIN} {BLOB} {src.name}", flush=True)
    subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                    "-I", folder, str(Path(__file__).with_suffix(".c")), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
