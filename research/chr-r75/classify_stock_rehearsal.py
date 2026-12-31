"""Read-only evidence classifier. Never imports or starts device tools."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

EXE = "8303ef37244ae860e07990c5daacc84311bf394715d03481b5367af258642e28"
ARCHIVE = "25db574b01eb6efba40175538f3970200cf6f803df57f503d7cf44e3a3d55e5b"
BLOCKED = [f"CHR-USB{i:02d}" for i in range(3, 9)]
ID = {"idcode": "0x0001281b", "manufacturer": "Gowin", "family": "GW5A",
      "model": "GW5A-25", "irlength": 8}
STOCK_VERSION = "18.14"


def classify(report, observation):
    failures = []
    def require(condition, name):
        if condition is not True:
            failures.append(name)
    def obj(value):
        return value if isinstance(value, dict) else {}
    def exact_int(value, expected):
        return type(value) is int and value == expected

    report, observation = obj(report), obj(observation)
    require(report.get("schema") == "pixsel.chromatic.diagnostics/2", "schema")
    require(report.get("tool") == "CHR-USB-R02", "tool")
    require(report.get("exe_sha256") == EXE, "executable_hash")
    require(report.get("archive_sha256") == ARCHIVE, "archive_hash")
    require(report.get("blocked_stages") == BLOCKED, "unchanged_blocked_stages")
    require(report.get("firmware_loaded") is False, "firmware_loaded")
    require(report.get("cart_commands") is False, "cart_commands")
    require(exact_int(report.get("sd_sectors_read"), 0), "sd_sectors_read")
    require(report.get("stock_boot") == "OWNER_CONFIRMED_NORMAL", "stock_boot")
    inv = obj(report.get("inventory"))
    require(inv.get("Links") == [{"Status": "OK", "Service": "WinUSB"}], "single_jtag_link")
    require(inv.get("Composite") == [{"Status": "OK"}], "single_stock_composite")
    scan = obj(report.get("scan"))
    require(scan.get("attempted") is True, "scan_attempted")
    require(scan.get("status") == "FPGA_ID_MATCH", "scan_status")
    require(scan.get("termination_confirmed") is True, "terminated")
    require(exact_int(scan.get("exit_code"), 0), "exit_code")
    require(scan.get("identity") == ID, "fpga_identity")
    require(type(scan.get("stdout_length")) is int and scan["stdout_length"] > 0, "stdout_present")
    require(type(scan.get("stderr_length")) is int and scan["stderr_length"] >= 0, "stderr_length")
    # Owner observation ties this particular receipt to this run; not attestation.
    require(observation.get("receipt_created_utc") == report.get("created_utc"), "receipt_correlation")
    try:
        stamp = datetime.fromisoformat(report["created_utc"].replace("Z", "+00:00"))
        require(stamp.tzinfo is not None and stamp.utcoffset() == timezone.utc.utcoffset(stamp), "utc_time")
    except (KeyError, TypeError, ValueError, AttributeError):
        failures.append("utc_time")
    for k in ("same_unit", "empty_slot_throughout", "usb_unplugged_before",
              "usb_unplugged_after", "normal_stock_boot_before", "normal_stock_boot_after",
              "ordinary_power_switch_cycle", "one_scan_only"):
        require(observation.get(k) is True, k)
    require(observation.get("anomaly") is False, "no_anomaly")
    require(observation.get("power_source") == "OFFICIAL_MODRETRO_RECHARGEABLE", "power_source")
    require(observation.get("fpga_before") == STOCK_VERSION, "baseline_version")
    require(observation.get("fpga_after") == STOCK_VERSION, "post_scan_version")
    return {"schema": "pixsel.chromatic.r75a-review/1",
            "status": "STOCK_OWNER_OBSERVATIONS_AND_SCAN_CONSISTENT" if not failures else "HOLD",
            "failed_checks": failures,
            "evidence_scope": "SUPPLIED_RECEIPT_AND_OWNER_OBSERVATIONS_ONLY",
            "device_attested": False, "flash_equivalence_proven": False,
            "reload_qualified": False, "custom_recovery_proven": False,
            "programming_authorized": False, "usb03_08_authorized": False}


def read_json(path):
    def unique_pairs(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError("duplicate JSON field")
            d[k] = v
        return d
    data = Path(path).read_bytes()
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_pairs), hashlib.sha256(data).hexdigest()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scan_receipt")
    p.add_argument("owner_observations")
    args = p.parse_args()
    try:
        report, report_hash = read_json(args.scan_receipt)
        obs, obs_hash = read_json(args.owner_observations)
        result = classify(report, obs)
        result.update(receipt_sha256=report_hash, observations_sha256=obs_hash)
    except (OSError, ValueError, UnicodeError) as exc:
        result = classify({}, {})
        result.update(input_error=type(exc).__name__)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] != "HOLD" else 1)
