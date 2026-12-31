"""Read-only verification of the supplied R75B stock reload receipt and lock."""
import argparse, hashlib, json
from datetime import datetime, timezone
from pathlib import Path

EXE = "8303ef37244ae860e07990c5daacc84311bf394715d03481b5367af258642e28"
ARCHIVE = "25db574b01eb6efba40175538f3970200cf6f803df57f503d7cf44e3a3d55e5b"
STAGES = [f"CHR-USB{i:02d}" for i in range(3,9)]
INV = {"links":[{"status":"OK","winusb":True}],"composite":[{"status":"OK"}]}

def no_dups(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate field")
        d[k]=v
    return d

def verify(receipt_path, lock_path):
    path=Path(receipt_path)
    data=path.read_bytes()
    lock=Path(lock_path).read_bytes()
    r=json.loads(data.decode("utf-8-sig"),object_pairs_hook=no_dups)
    fail=[]
    def need(c,n):
        if c is not True: fail.append(n)
    def nint(x): return type(x) is int
    def obj(x): return x if isinstance(x,dict) else {}
    r=obj(r)
    need(lock==path.name.encode("utf-8"),"lock_exact_report_name")
    need(r.get("schema")=="pixsel.chromatic.stock-reload/1","schema")
    need(r.get("tool")=="CHR-R75B","tool")
    need(r.get("status")=="STOCK_RESTART_AND_BOOT_OBSERVED","status")
    need(r.get("stage")=="complete","stage")
    need(r.get("exe_sha256")==EXE,"exe_pin")
    need(r.get("archive_sha256")==ARCHIVE,"archive_pin")
    for k in ("baseline_usb_absent","owner_setup_confirmed","consent","attempt_reserved","reload_attempted",
              "same_inventory_after","connected_stock_normal","power_usb_unchanged","final_stock_normal","final_usb_absent"):
        need(r.get(k) is True,k)
    for k in ("baseline_fpga","connected_fpga","final_fpga"): need(r.get(k)=="18.14",k)
    need(r.get("inventory_before")==INV,"inventory_before")
    need(r.get("inventory_after")==INV,"inventory_after")
    need(r.get("visible_restart")=="YES","owner_visible_restart")
    need(r.get("anomaly")=="NO","no_owner_anomaly")
    for k in ("firmware_file_supplied","flash_write_requested","flash_erase_requested","cart_commands","custom_candidate_authorized"): need(r.get(k) is False,k)
    need(nint(r.get("sd_sectors_read")) and r["sd_sectors_read"]==0,"sd_read_count")
    need(r.get("blocked_stages")==STAGES,"blocked_stages")
    monitor=obj(r.get("monitor"))
    for k in ("pre_sample_confirmed","stock_absence_observed","stock_return_observed","transition_observed"): need(monitor.get(k) is True,"monitor_"+k)
    need(monitor.get("unexpected_or_bad_sample") is False,"monitor_no_bad_sample")
    need(nint(monitor.get("post_samples")) and monitor["post_samples"]>=2,"monitor_sample_count")
    for mode in ("scan","reload"):
        t=obj(r.get(mode))
        for k in ("attempted","started","termination_confirmed","id_match"): need(t.get(k) is True,mode+"_"+k)
        need(t.get("status")=="TOOL_RESULT_CONSISTENT",mode+"_status")
        need(t.get("error_text_detected") is False,mode+"_no_error")
        need(nint(t.get("exit_code")) and t["exit_code"]==0,mode+"_exit")
        need(nint(t.get("stderr_length")) and t["stderr_length"]==0,mode+"_stderr")
        need(nint(t.get("stdout_length")) and t["stdout_length"]>0,mode+"_stdout")
        need(nint(t.get("dispatch_ms")) and nint(t.get("finished_ms")) and 0 <= t["finished_ms"]-t["dispatch_ms"] <= 24000,mode+"_bounded_elapsed")
    try:
        stamp=datetime.fromisoformat(r["created_utc"].replace("Z","+00:00"))
        need(stamp.utcoffset()==timezone.utc.utcoffset(stamp),"timestamp_utc")
        need(int(stamp.timestamp()*1000)<=r["scan"]["dispatch_ms"]<=r["scan"]["finished_ms"]<=r["reload"]["dispatch_ms"]<=r["reload"]["finished_ms"],"ordered_dispatch")
    except (ValueError,KeyError,TypeError,AttributeError): fail.append("timestamp")
    result={"checkpoint":"CHR-R75B","status":"STOCK_RELOAD_OBSERVED_AND_STOCK_BOOT_CONFIRMED" if not fail else "HOLD",
       "receipt_sha256":hashlib.sha256(data).hexdigest(),"lock_sha256":hashlib.sha256(lock).hexdigest(),
       "failed_checks":fail,"checked_scope":"supplied owner report and matching local marker; no independent cryptographic attestation",
       "physical_stock_reload_observed":not fail,"flash_equivalence_proven":False,"recovery_from_custom_sram_proven":False,
       "board_electrical_qualified":False,"custom_candidate_authorized":False,"blocked_stages":STAGES}
    if not fail:
        result.update(created_utc=r["created_utc"],exe_sha256=r["exe_sha256"],archive_sha256=r["archive_sha256"],
             fpga_versions=[r[k] for k in ("baseline_fpga","connected_fpga","final_fpga")],
             scan_elapsed_ms=r["scan"]["finished_ms"]-r["scan"]["dispatch_ms"],
             reload_elapsed_ms=r["reload"]["finished_ms"]-r["reload"]["dispatch_ms"],
             post_samples=monitor["post_samples"],stock_usb_disappearance=True,stock_usb_return=True,
             owner_visible_restart=True,stock_operation_normal_after=True,unplugged_stock_boot_normal=True,
             scan_exit_code=0,reload_exit_code=0,scan_stderr_length=0,reload_stderr_length=0,
             no_flash_operation_requested=True,firmware_file_supplied=False,sd_sectors_read=0)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("receipt");p.add_argument("lock")
    a=p.parse_args(); result=verify(a.receipt,a.lock); print(json.dumps(result,indent=2));raise SystemExit(0 if not result["failed_checks"] else 1)
