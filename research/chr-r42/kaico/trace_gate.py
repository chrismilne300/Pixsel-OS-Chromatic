"""Audit prior captured CPU traces only; never opens a device or emits a ROM.

The caller supplies a directory containing exact previously published receipts.
The hashes deliberately bind the evidence; this is not a driver or authorization.
"""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path

PINS = {
    "chr-r37_entry_native_receipt.json": "f3beb02a998f4bdf9084f7ebc227d5c815579d80",
    "chr-r37_entry_cfg_receipt.json": "68cdd3de545abf6ac69f73330f867794cb8fef6e",
    "chr-r29_transport_adapted-native-receipt.json": "9f6fe4454cbe641d2d245649a99f36d232b890d9",
    "chr-r29_transport_lifecycle.json.gz.b64": "8c474de32c297f5b1938099cbf223df824570035",
    "chr-r34_read_gate_receipt.json": "b28bbf1df0ca0d4e9ab7d054bffc6b57927de7da",
    "chr-r34_receipt_summary.json": "79c4701e6e3506a120061a138633458fdac5e396",
}
CAPTURE = "2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd"
EMULATOR = "314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c"
INV = 0xffffffff

class EvidenceError(ValueError): pass

def check(value, label):
    if not value:
        raise EvidenceError(label)

def read_pinned(root, name):
    path = root / name
    data = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    check(blob == PINS[name], "pinned blob mismatch: " + name)
    if name.endswith(".b64"):
        data = gzip.decompress(base64.b64decode(data))
    raw = data.decode("utf-8")
    obj, end = json.JSONDecoder().raw_decode(raw)
    # Two pinned historical receipts include a known terminal banner.
    check(raw[end:].strip() in ("", "Program is running, use 'interrupt' to stop execution."),
          "unexpected receipt trailer")
    return obj

def audit(entry, cfg, sector, life, gate, relocation):
    check(entry["capture_sha256"] == cfg["capture_sha256"] == sector["rom_sha256"] ==
        gate["capture_digest"] == CAPTURE, "capture identity")
    check(entry["sameboy_sha256"] == sector["emulator_sha256"] == EMULATOR, "CPU identity")
    check(all(x["physical_access"] is False for x in (cfg,sector,life,gate,relocation)), "modeled evidence only")
    check(cfg["direct_out_of_rom_transfers"] == [["0x5ce", "0xc000", "0xc3"]] and cfg["jp_hl"] == [],
          "CFG entry boundary")
    paths = {
        "cold": ("0x4b34", [[0xbf00,4],[0xbf80,2],[0xbf00,5]]+
                 [[0xbf80,i] for i in range(24,32)]+[[0xbf00,4],[0xbf80,3]],32768,2,0),
        "warm": ("0x4b34", [],0,0,0),
        "overlay": ("0x4b34",[[0xbf00,5]]+[[0xbf80,i] for i in range(8,16)],0,30721,30720),
        "handoff": ("0x100",[[0xbf00,7],[0xbf80,12]],0,6,0),
    }
    check(len(entry["results"])==8 and {(r["model"],r["case"]) for r in entry["results"]}==
          {(m,p) for m in (2,517) for p in paths}, "entry coverage")
    for r in entry["results"]:
        check(r["physical_access"] is False and r["actual_cartridge_writes"] == 0, "entry hardware effect")
        fields = ("stop_pc","modeled_selector_stores","modeled_mirror_payload_writes","modeled_logical_rom_writes","modeled_window_reads")
        check(tuple(r[k] for k in fields) == paths[r["case"]], "entry mode/trace mismatch")
    check(gate["handoff"]["selector"]==7 and gate["stock_helper"]["selector"]==2 and
          gate["game_mode_selector_differs"] is True, "mapper vs SD selector")
    check(gate["physical_decode_proven"] is False and gate["no_bus_write_listing_proven"] is False,
          "physical mode not qualified")
    check(relocation["success_cart_attempts_after"] == 19 and relocation["success_cart_attempts_before"] == 22 and
          relocation["physical_access"] is False and relocation["rom_emitted"] is False, "relocated bus attempts")
    success=0
    check(len(sector["results"])==30, "sector coverage")
    for r in sector["results"]:
        check(r["effective_cart_writes"]==0 and r["guards"] and r["stack_balanced"], "sector effects")
        check(len(r["commands"])==1 and r["commands"][0]["command"]==82 and r["commands"][0]["arg"]==r["lba"], "sector request binding")
        if r["fault"] is None:
            check(r["status"]==0 and r["cursor"]==r["lba"]+1 and r["copy_writes"]==512 and r["stream_reads"]==515,
                  "complete sector")
            success+=1
        else:
            check(r["status"]!=0 and r["cursor"]==INV and r["copy_writes"]==0, "failed sector must expose no bytes")
    check(success==6, "sector success count")
    check(life["fixture_only"] is True and life["backend_state_synthetic"] is True and len(life["results"])==22,
          "lifecycle provenance")
    stats={"calls":0,"command_attempts":0,"successful_reads":0,"terminal_failures":0,"sticky_refusals":0,"blocked_attempts":0}
    for scenario in life["results"]:
        cursor=INV; state="idle"; sticky=False
        for r in scenario["records"]:
            stats["calls"]+=1; stats["command_attempts"]+=len(r["commands"]); stats["blocked_attempts"]+=r["blocked"]
            check(r["initial_state"]==state and r["effective_cart_writes"]==0 and r["guards"] and r["stack_balanced"],"lifecycle initial state")
            cmds=[(c["cmd"],c["arg"]) for c in r["commands"]]
            check(all(c[0] in (76,82) for c in cmds), "unexpected modeled command")
            if sticky:
                check(r["e"]==225 and r["sticky"]==1 and r["cursor"]==INV and not cmds and r["copy_writes"]==0 and r["blocked"]==0,
                      "sticky refusal")
                stats["sticky_refusals"]+=1
            elif r["e"]!=0:
                check(r["sticky"]==1 and r["cursor"]==INV and r["copy_writes"]==0,"terminal failure")
                sticky=True
                stats["terminal_failures"]+=1
            elif r["kind"]=="read":
                lba=r["lba"]
                wanted=[(82,lba)] if state=="idle" else ([] if cursor==lba else [(76,0),(82,lba)])
                check(cmds==wanted and r["source"]==lba and r["cursor"]==lba+1 and r["copy_writes"]==512 and
                      r["nread"]==515 and r["final_state"]=="reading" and not r["sticky"],"read lifecycle binding")
                stats["successful_reads"]+=1
            else:
                check(r["kind"]=="close" and cmds==([(76,0)] if state=="reading" else []) and
                      r["final_state"]=="idle" and r["cursor"]==INV and r["copy_writes"]==0,"close lifecycle")
            state=r["final_state"]; cursor=r["cursor"]
        check(scenario["final_state"]==state,"final state mismatch")
    check(stats==dict(calls=58,command_attempts=38,successful_reads=18,terminal_failures=18,sticky_refusals=18,blocked_attempts=734),
          "lifecycle count mismatch")
    return dict(scope="retrospective validation of pinned modeled receipts, no rerun of native CPU",capture_sha256=CAPTURE,
                entry_cases=8,entry_path_physical_qualified=False,normal_mode_sd_allowed=False,
                modeled_single_reads=30,modeled_successful_single_reads=success,modeled_lifecycle=stats,physical_access=False,
                physical_read_allowed=False,physical_write_allowed=False,rom_emitted=False)

def evaluate(root):
    return audit(*(read_pinned(root,n) for n in PINS))

def authorize_backend(mode):
    # Historical CPU traces do not authorize any hardware endpoint.
    check(mode=="fixture", "hardware/cached/unknown endpoint not authorized")
    return "fixture_only"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("receipt_directory", type=Path)
    parser.add_argument("--backend",default="fixture")
    args=parser.parse_args()
    authorize_backend(args.backend)
    print(json.dumps(evaluate(args.receipt_directory),indent=2))
if __name__=="__main__":
    main()
