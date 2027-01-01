#!/usr/bin/env python3
"""CHR-R94 source overlay and native host test. No device or programmer I/O.

Upstream Shiny Relay f38b41d, GPLv3; retain upstream source and notices.
This is an X7-only write restriction, not a universally read-only firmware.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REV = "f38b41dc689741e7a51eb4917077999e754c0600"
PINS = json.loads((HERE / "pins.json").read_text())
CF = "mcu/components/nw/cartflash/"
ESP = CF + "cf_esp.c"
X7 = CF + "cf_x7.c"
DEV = CF + "cf_dev.c"
TEST = CF + "host/cf_everdrive_test.c"


def pinned(source, path):
    data = (source / path).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != PINS[path]:
        raise ValueError(f"Wrong {REV} source: {path}")
    return data


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError("Unexpected upstream source layout")
    return text.replace(before, after, 1)


def overlay(source):
    esp, x7, dev = [pinned(source, p).decode("utf8") for p in (ESP, X7, DEV)]
    # Mode 3 is rejected before allocation, overlay, boot selection or cart cycle.
    esp = replace_once(esp, "mode < 0 || mode > 3", "mode < 0 || mode > 2")
    # Defence in depth: even a stale mode-3 field cannot select the writer image.
    esp = replace_once(esp,
        "case 3: *size = sizeof cf_everdrive_rw_bin; return cf_everdrive_rw_bin;",
        "case 3: *size = sizeof cf_everdrive_ro_bin; return cf_everdrive_ro_bin;")
    x7 = replace_once(x7,
        "    if (!running)\n        download_dest = !!e;",
        "    (void)e;\n    download_dest = 0; /* CHR-R94: no X7 download destination */")
    x7 = replace_once(x7,
        '        X7_SetDownloadDestination(!strcmp(argv[3], "on"));',
        '        if (!strcmp(argv[3], "on")) { puts("x7: write disabled"); return 1; }\n'
        '        X7_SetDownloadDestination(0);')
    x7 = replace_once(x7,
        '    if (running)\n        return "X7 IS BUSY";',
        '    /* CHR-R94: refuse before NVS, staging, power, bridge or SD I/O. */\n'
        '    return "X7 WRITE DISABLED";\n'
        '    if (running)\n        return "X7 IS BUSY";')
    # Also refuse the lower-level on-device writer start before PSRAM ownership.
    dev = replace_once(dev, "int CfDev_X7Start(void)\n{\n",
        "int CfDev_X7Start(void)\n{\n    return -1; /* CHR-R94: writer start disabled */\n")
    dev = replace_once(dev, 'else if (!strcmp(argv[2], "everdrive-write")) mode = 3;',
        'else if (!strcmp(argv[2], "everdrive-write")) { puts("cart: X7 write disabled"); return 1; }')
    dev = replace_once(dev, "probe [flashid|everdrive|everdrive-write]",
        "probe [flashid|everdrive]")
    assert "return cf_everdrive_rw_bin" not in esp
    return {ESP: esp, X7: x7, DEV: dev}


def generate(source, destination):
    source, destination = source.resolve(), destination.resolve()
    if destination.is_relative_to(source):
        raise ValueError("Overlay must be outside upstream checkout")
    patched = overlay(source)
    destination.mkdir(parents=True, exist_ok=False)
    for path, data in patched.items():
        p = destination / path
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
    return patched


def run(cmd, **kwargs):
    subprocess.run([str(x) for x in cmd], check=True, timeout=120, **kwargs)


def test(source):
    cc = os.getenv("CC", "cc")
    with tempfile.TemporaryDirectory(prefix="pixsel-r94-") as tmp:
        root = Path(tmp) / "src"
        for path in PINS:
            p = root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(pinned(source, path))
        print(f"Verified {len(PINS)} pinned source inputs", flush=True)
        base = root / "mcu/components"
        nw = base / "nw"
        cf = nw / "cartflash"
        driver = root / TEST
        args = [cc, "-std=gnu11", "-O2", "-DNW_CARTFLASH", "-I"+str(cf), "-I"+str(nw),
                driver, cf/"cf_sha256.c", cf/"cf_chips.c", nw/"nw_esp.c"]
        exe = Path(tmp)/"baseline"
        run(args + ["-o", exe])
        run([exe])
        # Only staged copies change, never the upstream checkout.
        for path, code in overlay(source).items():
            (root / path).write_text(code, encoding="utf8")
        t = driver.read_text()
        t = replace_once(t, "mode < 4", "mode < 3")
        t = replace_once(t,
            "        if (mode == 3) assert(image == cf_everdrive_rw_bin && n == sizeof cf_everdrive_rw_bin);",
            "        c.probe_flashid = 3;\n"
            "        assert(probe_image(&c, &n) == cf_everdrive_ro_bin && n == sizeof cf_everdrive_ro_bin);")
        t = replace_once(t, "cycles == 4 && holds == 4 && boots == 4",
                            "cycles == 3 && holds == 3 && boots == 3")
        t = replace_once(t, "    assert(cf_esp_arm_probe(&c, 4) == CF_D_ABORTED);",
                            "    assert(cf_esp_arm_probe(&c, 4) == CF_D_ABORTED);\n"
                            "    assert(cf_esp_arm_probe(&c, 3) == CF_D_ABORTED);\n"
                            "    assert(!c.probe_armed && !c.pbuf);")
        t = replace_once(t, "cycles == 4 && !c.pbuf", "cycles == 3 && !c.pbuf")
        driver.write_text(t)
        exe = Path(tmp)/"readonly-probe"
        run(args + ["-o", exe])
        run([exe])
        print("PASS: native mode-3 refusal before allocation/cycle; read-only mode and proxy preserved.", flush=True)
        # Compile actual patched X7 controller, retaining the production headers.
        # Link only functions used by gate test; external I/O functions have no
        # implementations, so a reachable call to them fails at link time.
        exe = Path(tmp)/"readonly-worker"
        incs = [cf/"host/x7stub", base/"sdcard/host/stub", base/"fatfs/src",
                base/"fatfs/diskio", cf, nw]
        run([cc, "-std=gnu11", "-O2", "-ffunction-sections", "-fdata-sections",
             *["-I"+str(p) for p in incs], HERE/"test_worker_gate.c",
             cf/"cf_x7.c", "-Wl,--gc-sections", "-o", exe])
        run([exe])
        print("PASS: source overlay; host native tests only; no firmware image.", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--overlay", type=Path)
    a = p.parse_args()
    if a.overlay:
        for path in generate(a.source, a.overlay):
            print(path)
    else:
        test(a.source)
