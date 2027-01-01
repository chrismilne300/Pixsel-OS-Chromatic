#!/usr/bin/env python3
"""CHR-R95 — Windows build-only runner. No device access or firmware loading."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "chr-r94"))
import build_readonly

M = json.loads((HERE / "build_manifest.json").read_text())
REV = M["commit"]
REMOTE = "https://github.com/twodayslate/shinyrelay.git"
GOWIN_DEFAULT = Path(r"C:\Gowin\Gowin_V1.9.12.04_x64\IDE\bin\gw_sh.exe")
IDF_PROFILE = "sdkconfig.defaults;sdkconfig.usbcart"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def blob_id(path):
    data = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def record_file(path, root):
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError("Missing or empty build output: " + str(path.relative_to(root)))
    return dict(path=path.relative_to(root).as_posix(),
                size=path.stat().st_size, sha256=sha(path))


def verify_inputs(root):
    rows = M["fpga_files"] + M["build_files"]
    for row in rows:
        p = root / row["path"]
        if not p.is_file() or blob_id(p) != row["blob"]:
            raise RuntimeError("Pinned input differs: " + row["path"])
    # R94 also verifies its exact 34 source inputs before any overlay.
    for name in build_readonly.PINS:
        build_readonly.pinned(root, name)
    return len(M["fpga_files"]), len(M["build_files"]), len(build_readonly.PINS)


def run_logged(args, cwd, log, *, env=None):
    """Only fixed build/source commands; no shell or device tool."""
    print("Running:", Path(args[0]).name, "— log:", log.name, flush=True)
    with log.open("x", encoding="utf8", errors="replace") as out:
        with subprocess.Popen([str(x) for x in args], cwd=cwd, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf8", errors="replace") as proc:
            for line in proc.stdout:
                out.write(line)
                out.flush()
                print(line, end="", flush=True)
            code = proc.wait()
    if code:
        raise RuntimeError(f"{Path(args[0]).name} exited {code}; see {log.name}")
    return log.read_text(encoding="utf8", errors="replace").strip()


def git_source(git, root, logs, local_source=None):
    root.mkdir()
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    cmds = [
        ("init", ["init", "--quiet"]),
        ("line-endings", ["config", "core.autocrlf", "false"]),
        ("fetch", ["fetch", "--no-tags", "--depth=1", str(local_source or REMOTE), REV]),
        ("checkout", ["checkout", "--quiet", "--detach", REV]),
        ("head", ["rev-parse", "HEAD"]),
        ("tree", ["rev-parse", "HEAD^{tree}"]),
        ("mister", ["rev-parse", "HEAD:fpga/esp32t/src/Gameboy_MiSTer"]),
        ("clean", ["status", "--porcelain", "--untracked-files=all"]),
    ]
    results = {}
    for tag, args in cmds:
        results[tag] = run_logged([git, *args], root, logs/f"git-{tag}.log", env=env)
    if (results["head"], results["tree"], results["mister"], results["clean"]) != (
            REV, M["tree"], M["mister_tree"], ""):
        raise RuntimeError("Checkout identity or cleanliness does not match R95")


def fpga_command(gowin):
    return [gowin, "build.tcl"]


def mcu_command(python, idf):
    return [python, idf, "-B", "build/pixsel-r95",
            "-D", "SDKCONFIG=build/pixsel-r95/sdkconfig",
            "-D", "SDKCONFIG_DEFAULTS="+IDF_PROFILE,
            "-D", "SHINYRELAY_CART_CLINIC_BMP=", "build"]


def resolve_gowin(path):
    p = Path(path).resolve()
    if not p.is_file() or p.name.casefold() != "gw_sh.exe":
        raise RuntimeError("Gowin 1.9.12.04 Standard executable not found at " + str(p))
    if sha(p) != M["gowin_sha256"]:
        raise RuntimeError("Gowin executable differs from the owner-qualified R64B/R65 compiler. Stop for review.")
    return p


def resolve_idf():
    # Require the official ESP-IDF command prompt environment, not a random executable.
    idf_path = os.environ.get("IDF_PATH")
    venv = os.environ.get("IDF_PYTHON_ENV_PATH")
    if not idf_path or not venv:
        raise RuntimeError("Open an ESP-IDF 5.3.4 Command Prompt and run the MCU stage there.")
    idf = Path(idf_path).resolve() / "tools/idf.py"
    python = Path(venv).resolve() / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not idf.is_file() or not python.is_file():
        raise RuntimeError("ESP-IDF environment incomplete.")
    return python, idf


def verify_sdkconfig(path):
    cfg = path.read_text(encoding="utf8")
    if ("CONFIG_NW_CARTFLASH=y" not in cfg.splitlines() or
            re.search(r"^CONFIG_NW_(?:CARTFLASH_WIFI|AIRDROP|OTA_TEST_NO_CONFIRM|CARTFLASH_GBT|DL_BENCH)=y$", cfg, re.M)):
        raise RuntimeError("Unexpected USB-only configuration")
    if 'CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions.csv"' not in cfg.splitlines():
        raise RuntimeError("Unexpected partition configuration")


def apply_overlay(root):
    patched = build_readonly.overlay(root)
    hashes = {}
    for name, content in patched.items():
        file = root / name
        file.write_bytes(content.encode("utf8"))
        hashes[name] = sha(file)
    if hashes != M["overlay_sha256"]:
        raise RuntimeError("Generated overlay differs from R94 native-tested source")
    return hashes


def outputs(root, stage):
    if stage == "fpga":
        base = root / "fpga/esp32t/impl/pnr"
        artifacts = [record_file(base / n, root) for n in ("evt1_x2.fs", "evt1_x2.bin")]
        reports = [record_file(p, root) for p in sorted(base.glob("evt1_x2.*"))
                   if p.suffix in (".html", ".tr", ".txt") and p.is_file() and p.stat().st_size]
        if not any("tr" in Path(p["path"]).name.split(".")[1:] for p in reports):
            raise RuntimeError("No nonempty timing report; review build log")
    else:
        base = root / "mcu/build/pixsel-r95"
        artifacts = [record_file(base / n, root) for n in (
            "mcu_fw.bin", "bootloader/bootloader.bin", "partition_table/partition-table.bin")]
        verify_sdkconfig(base/"sdkconfig")
        reports = [record_file(base/n, root) for n in ("sdkconfig", "mcu_fw.map")]
    return artifacts, reports


def save_report(path, receipt):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
    tmp.replace(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("fpga", "mcu"))
    p.add_argument("--gowin", type=Path, default=GOWIN_DEFAULT)
    p.add_argument("--source", type=Path, help="Optional local Git repository containing the exact pinned commit")
    p.add_argument("--workspace", type=Path, default=Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) /
                   "PixselStudios/ChromaticBuilds")
    args = p.parse_args()
    parent = args.workspace.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f"CHR-R95-{args.stage}-", dir=parent))
    root = work / "source"
    logs = work / "logs"
    logs.mkdir()
    report = work / "R95-build-report.json"
    receipt = dict(checkpoint="CHR-R95", stage=args.stage,
                   created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   source_commit=REV, status="STARTED", compilation_attempted=False,
                   device_calls=0, firmware_loaded=False, hardware_qualified=False,
                   timing_reviewed=False, pin_map_reviewed=False, recovery_qualified=False)
    save_report(report, receipt)
    print("\nPIXSEL OS CHROMATIC R95 — BUILD ONLY. Keep Chromatic disconnected.\n")
    print("Session:", work, flush=True)
    try:
        git = shutil.which("git")
        if not git:
            raise RuntimeError("Git for Windows is required.")
        if args.stage == "fpga":
            gowin = resolve_gowin(args.gowin)
            receipt["compiler_sha256"] = sha(gowin)
        else:
            python, idf = resolve_idf()
            version = run_logged([python, idf, "--version"], work, logs/"idf-version.log")
            if not re.search(r"ESP-IDF\s+v?5\.3\.4(?:\s|$)", version):
                raise RuntimeError("Exact ESP-IDF 5.3.4 required.")
            receipt["idf_version"] = version
        local = args.source.resolve() if args.source else None
        if local is not None and not local.is_dir():
            raise RuntimeError("Local source repository not found")
        git_source(git, root, logs, local)
        fpga_count, build_count, r94_count = verify_inputs(root)
        receipt.update(source_verified=True, enabled_fpga_files=fpga_count,
                       build_files=build_count, r94_inputs=r94_count)
        if args.stage == "mcu":
            receipt["overlay_sha256"] = apply_overlay(root)
            receipt["profile"] = IDF_PROFILE
            receipt["preassembled_sm83_reused"] = True
        else:
            receipt["gowin_place_option"] = "2"
        receipt["compilation_attempted"] = True
        save_report(report, receipt)
        if args.stage == "fpga":
            env = dict(os.environ, GOWIN_PLACE_OPTION="2")
            run_logged(fpga_command(gowin), root/"fpga/esp32t", logs/"gowin.log", env=env)
        else:
            run_logged(mcu_command(python, idf), root/"mcu", logs/"idf-build.log")
        receipt["artifacts"], receipt["reports"] = outputs(root, args.stage)
        receipt["status"] = "BUILD_OUTPUT_PRESENT_REVIEW_REQUIRED"
    except Exception as exc:
        receipt["status"] = "BLOCKED"
        receipt["error"] = str(exc)
        print("\nSTOP:", exc, flush=True)
    finally:
        save_report(report, receipt)
        print("\nReport:", report, "\nDo not load generated files. Send the report for review.", flush=True)
    return 0 if receipt["status"] == "BUILD_OUTPUT_PRESENT_REVIEW_REQUIRED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
