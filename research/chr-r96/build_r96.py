#!/usr/bin/env python3
"""CHR-R96 FPGA build-only experiments; no hardware access or feature pruning."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "chr-r95"))
import build_r95 as base

CONFIG = "fpga/esp32t/impl/evt1_x2_process_config.json"
PROFILES = {
    "A": {"place": 1, "replicate": True, "description": "Placement algorithm 1 only"},
    "B": {"place": 2, "replicate": False, "description": "Resource replication off only"},
}
BASELINE = {"Place_Option": "0", "Route_Option": "1", "Replicate_Resources": True,
            "Run_Timing_Driven": True, "PlaceInRegToIob": True,
            "PlaceOutRegToIob": True, "PlaceIoRegToIob": True, "Map_Option": "1",
            "Clock_Route_Order": 1, "Correct_Hold_Violation": True, "Route_Maxfan": 23,
            "Co-Place_IO_Registers": False,
            "INCREMENTAL_PLACE_ONLY": "0", "INCREMENTAL_PLACE_AND_ROUTING": "0"}


def config_edit(raw, profile):
    cfg = json.loads(raw)
    if any(cfg.get(k) != v for k, v in BASELINE.items()):
        raise RuntimeError("Pinned process configuration does not match R95 baseline")
    if profile["replicate"]:
        return raw
    changed, n = re.subn(rb'("Replicate_Resources"\s*:\s*)true\b', rb'\g<1>false', raw)
    if n != 1 or json.loads(changed) != dict(cfg, Replicate_Resources=False):
        raise RuntimeError("Config edit is not exactly one boolean")
    return changed


def apply_experiment(root, profile):
    path = root / CONFIG
    before = base.sha(path)
    expected = next(x["blob"] for x in base.M["build_files"] if x["path"] == CONFIG)
    if base.blob_id(path) != expected:
        raise RuntimeError("Configuration is not the original pinned blob")
    raw = path.read_bytes()
    edited = config_edit(raw, profile)
    if edited != raw:
        path.write_bytes(edited)
    for row in base.M["fpga_files"] + base.M["build_files"]:
        if row["path"] != CONFIG and base.blob_id(root / row["path"]) != row["blob"]:
            raise RuntimeError("Unexpected input change: " + row["path"])
    return {
        "path": CONFIG, "before_sha256": before, "after_sha256": base.sha(path),
        "changed_keys": [] if raw == edited else ["Replicate_Resources"],
        "placement_override": profile["place"],
        "replicate_resources": int(profile["replicate"]),
        "rtl_edited": False, "other_design_build_pins_rechecked": True,
    }


def log_summary(log):
    opts = {}
    for key, value in re.findall(r"^IDE option: -([\w-]+) (.+)$", log, re.M):
        opts[key] = value.strip()
    override = re.findall(r"^Place option override: (\d+)\s*$", log, re.M)
    if len(override) == 1:
        opts["effective_place_option"] = override[0]
    unrouted = re.findall(r"PR0004[^\r\n]*?total\s+(\d+)\s+unrouted nets", log)
    return {"options": opts, "unrouted_nets_reported": int(unrouted[-1]) if unrouted else None,
            "clock_relationship_warnings": len(re.findall(r"\(CK3000\)", log)),
            "router_error_present": "PR0004" in log,
            "synthesis_finished": "GowinSynthesis finish" in log,
            "routing_phase_3_completed": "[90%] Routing Phase 3 completed" in log}


def verify_option_log(summary, profile):
    expected = {"effective_place_option": str(profile["place"]),
                "replicate_resources": str(int(profile["replicate"])),
                "route_option": "1", "timing_driven": "1", "map_option": "1",
                "ireg_in_iob": "1", "oreg_in_iob": "1", "ioreg_in_iob": "1",
                "clock_route_order": "1", "correct_hold_violation": "1",
                "route_maxfan": "23", "co-place_io_registers": "0",
                "inc_place": "0", "inc_pnr": "0"}
    if any(summary["options"].get(k) != v for k, v in expected.items()):
        raise RuntimeError("Incomplete or unexpected effective option log")
    if summary["router_error_present"] or summary["unrouted_nets_reported"] is not None:
        raise RuntimeError("Router reported unrouted nets")


def resources(path):
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf8", errors="replace")
    res = {}
    for label in ("Logic", "CLS", "BSRAM", "Register", "DSP"):
        match = re.search(r"^\s*" + label + r"\s*\|\s*([\d.]+)/([\d.]+)", text, re.M)
        if match:
            res[label] = {"used": float(match[1]), "capacity": float(match[2])}
    return res


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment", choices=tuple(PROFILES), default="A", nargs="?")
    parser.add_argument("--gowin", type=Path, default=base.GOWIN_DEFAULT)
    parser.add_argument("--source", type=Path, help="Optional local Git repository containing exact pinned commit")
    parser.add_argument("--workspace", type=Path, default=Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) /
                        "PixselStudios/ChromaticBuilds")
    args = parser.parse_args(argv)
    profile = PROFILES[args.experiment]
    parent = args.workspace.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    # New directory with inherited permissions; no ACL changes.
    work = parent / ("CHR-R96-fpga-" + args.experiment + "-" + uuid.uuid4().hex[:12])
    work.mkdir(exist_ok=False)
    root, logs = work / "source", work / "logs"
    logs.mkdir()
    report = work / "R96-build-report.json"
    receipt = dict(checkpoint="CHR-R96", stage="fpga", experiment=args.experiment,
                   profile=profile, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   source_commit=base.REV, status="STARTED", compilation_attempted=False,
                   device_calls=0, firmware_loaded=False, hardware_qualified=False,
                   timing_reviewed=False, pin_map_reviewed=False, recovery_qualified=False,
                   feature_equivalence_hardware_tested=False, mcu_build_attempted=False)
    base.save_report(report, receipt)
    print("PIXSEL OS CHROMATIC R96 — BUILD ONLY. Keep Chromatic disconnected.")
    print("Session:", work, "\nExperiment:", profile["description"], flush=True)
    try:
        git = shutil.which("git")
        if not git:
            raise RuntimeError("Git for Windows is required")
        gowin = base.resolve_gowin(args.gowin)
        receipt["compiler_sha256"] = base.sha(gowin)
        local = args.source.resolve() if args.source else None
        if local is not None and not local.is_dir():
            raise RuntimeError("Local source repository not found")
        base.git_source(git, root, logs, local)
        a, b, c = base.verify_inputs(root)
        receipt.update(source_verified=True, enabled_fpga_files=a, build_files=b, r94_inputs=c)
        change = apply_experiment(root, profile)
        receipt["config_change"] = change
        base.save_report(work / "R96-config-change.json", change)
        receipt["compilation_attempted"] = True
        base.save_report(report, receipt)
        env = dict(os.environ, GOWIN_PLACE_OPTION=str(profile["place"]))
        base.run_logged(base.fpga_command(gowin), root/"fpga/esp32t", logs/"gowin.log", env=env)
        summary = log_summary((logs/"gowin.log").read_text(encoding="utf8", errors="replace"))
        verify_option_log(summary, profile)
        receipt["artifacts"], receipt["reports"] = base.outputs(root, "fpga")
        pnr = root/"fpga/esp32t/impl/pnr"
        for name in ("evt1_x2.pin.html", "evt1_x2.rpt.txt"):
            base.record_file(pnr/name, root)
        receipt["status"] = "BUILD_OUTPUT_PRESENT_REVIEW_REQUIRED"
    except Exception as exc:
        receipt["status"] = "BLOCKED"
        receipt["error"] = str(exc)
        print("\nSTOP:", exc, flush=True)
    finally:
        try:
            log = logs/"gowin.log"
            if log.is_file():
                receipt["log_summary"] = log_summary(log.read_text(encoding="utf8", errors="replace"))
            receipt["resources"] = resources(root/"fpga/esp32t/impl/pnr/evt1_x2.rpt.txt")
        except Exception as exc:
            receipt["evidence_summary_error"] = str(exc)
        base.save_report(report, receipt)
        print("\nReport:", report, "\nDo not load generated files. Run Collect-R96-Evidence.cmd.", flush=True)
    return 0 if receipt["status"] == "BUILD_OUTPUT_PRESENT_REVIEW_REQUIRED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
