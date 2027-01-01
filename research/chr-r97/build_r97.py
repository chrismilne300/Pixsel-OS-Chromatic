"""R97 local, compile-only synthesis study; no device or firmware installation."""
import argparse, datetime, hashlib, json, os, re, shutil, sys, uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"chr-r96"),str(HERE.parent/"chr-r96"/"crc-study")]
import build_r96 as prior
import crc_share
import syn_compare
base=prior.base
BUILD="fpga/esp32t/build.tcl"
CONFIG=prior.CONFIG
TMEM="fpga/esp32t/src/rtl/EMU/ramcart.v"
LINE="fpga/esp32t/src/rtl/BSP/mm_burst_read_to_stream.v"
CASES=("baseline","crc","tmem","line")
ATTR=b' /* synthesis syn_ramstyle = "distributed_ram" */;'

def one(raw,old,new):
    if raw.count(old)!=1: raise ValueError("Expected exactly one source anchor")
    return raw.replace(old,new,1)

def pinned_edit(path,raw,case):
    if path==BUILD and case!="control":
        if not raw.endswith(b"run all\n") or raw.splitlines().count(b"run all") != 1: raise ValueError("Unexpected build Tcl ending")
        return one(raw,b"\nrun all\n",b"\nrun syn\n")
    if path==CONFIG and case=="control":
        prior.config_edit(raw,prior.PROFILES["A"]) # baseline guard, no change
        edited=one(raw,b'"Route_Option": "1"',b'"Route_Option": "2"')
        if json.loads(edited)!=dict(json.loads(raw),Route_Option="2"):
            raise ValueError("Unexpected route configuration change")
        return edited
    if path==crc_share.INPUT_PATH and case=="crc":
        return crc_share.generate(raw)
    if path==TMEM and case=="tmem":
        return one(raw,b"reg [11:0] tmem [0:127];",b"reg [11:0] tmem [0:127]"+ATTR)
    if path==LINE and case=="line":
        # Preserve original trailing comment and all read/write logic.
        return one(raw,b"reg [15:0] lineRam [LINE_DEPTH-1:0];",b"reg [15:0] lineRam [LINE_DEPTH-1:0]"+ATTR)
    return raw

def apply(root,case):
    allowed={BUILD} if case!="control" else {CONFIG}
    if case=="crc": allowed.add(crc_share.INPUT_PATH)
    if case=="tmem": allowed.add(TMEM)
    if case=="line": allowed.add(LINE)
    changed=[]
    for row in base.M["fpga_files"]+base.M["build_files"]:
        path=row["path"]; p=root/path
        if base.blob_id(p)!=row["blob"]: raise ValueError("Original pin mismatch: "+path)
        if path in allowed:
            raw=p.read_bytes(); new=pinned_edit(path,raw,case)
            if new==raw: raise ValueError("Expected edit not applied")
            before=hashlib.sha256(raw).hexdigest()
            p.write_bytes(new)
            changed.append({"path":path,"before_sha256":before,"after_sha256":base.sha(p)})
    if {c["path"] for c in changed}!=allowed: raise ValueError("Missing expected edit")
    for row in base.M["fpga_files"]+base.M["build_files"]:
        if row["path"] not in allowed and base.blob_id(root/row["path"])!=row["blob"]:
            raise ValueError("Unexpected input change")
    return changed

def audit(summary,case):
    # For the reproduction control, route=2; all else uses R95.
    p=2 if case!="control" else 3
    checked=dict(summary,options=dict(summary["options"]))
    if case=="control":
        if checked["options"].get("route_option")!="2": raise ValueError("Upstream route option not logged")
        checked["options"]["route_option"]="1"
    prior.verify_option_log(checked,{"place":p,"replicate":True})
    if checked["options"].get("convert_sdp32_36_to_sdp16_18") != "1":
        raise ValueError("SDP conversion setting differs from original")
    if not summary["synthesis_finished"]: raise ValueError("No synthesis completion in log")
    if case!="control" and ("routing_phase_3_completed" in summary and summary["routing_phase_3_completed"]):
        raise ValueError("Unexpected routing in synthesis-only study")

def run_case(work,case,gowin,git,local):
    work.mkdir(); logs=work/"logs"; logs.mkdir(); root=work/"source"
    report=work/"R97-build-report.json"
    result={"checkpoint":"CHR-R97","case":case,"status":"STARTED","source_commit":base.REV,
            "compiler_sha256":base.sha(gowin),"stage":"pnr" if case=="control" else "syn",
            "compilation_attempted":False,"hardware_qualified":False,"device_calls":0,
            "firmware_loaded":False,"timing_reviewed":False,"recovery_qualified":False,
            "feature_equivalence_verified":False}
    base.save_report(report,result)
    try:
        base.git_source(git,root,logs,local)
        a,b,c=base.verify_inputs(root)
        result.update(source_verified=True, enabled_fpga_files=a,build_files=b,r94_inputs=c)
        result["edits"]=apply(root,case)
        result["compilation_attempted"]=True
        base.save_report(report,result)
        env=dict(os.environ,GOWIN_PLACE_OPTION="3" if case=="control" else "2")
        log=logs/"gowin.log"
        base.run_logged(base.fpga_command(gowin),root/"fpga/esp32t",log,env=env)
        txt=log.read_text(encoding="utf8",errors="replace")
        if case!="control" and re.search(r"Running (placement|routing)|Placement Phase|Routing Phase",txt,re.I): raise ValueError("Unexpected placement")
        audit(prior.log_summary(txt),case)
        xml=work/syn_compare.REPORT
        rows=syn_compare.hierarchy(syn_compare.read_report(xml))
        result["synthesis_total"]=rows[next(iter(rows))]["total"]
        result["synthesis_hierarchy_paths"]=len(rows)
        if case=="control":
            result["artifacts"],result["reports"]=base.outputs(root,"fpga")
            for name in ("evt1_x2.pin.html","evt1_x2.rpt.txt"):
                base.record_file(root/"fpga/esp32t/impl/pnr"/name,root)
        result["status"]="REPORT_PRESENT_REVIEW_REQUIRED"
    except Exception as e:
        result["status"]="BLOCKED"; result["error"]=str(e)
        print("STOP:",e,flush=True)
    finally:
        log=logs/"gowin.log"
        if log.is_file(): result["log_summary"]=prior.log_summary(log.read_text(encoding="utf8",errors="replace"))
        result["pnr_resources"]=prior.resources(root/"fpga/esp32t/impl/pnr/evt1_x2.rpt.txt")
        base.save_report(report,result)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",nargs="?",choices=("synth","control"),default="synth")
    p.add_argument("--gowin",type=Path,default=base.GOWIN_DEFAULT)
    p.add_argument("--source",type=Path)
    p.add_argument("--workspace",type=Path,default=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"PixselStudios/ChromaticBuilds")
    args=p.parse_args()
    args.workspace.mkdir(parents=True,exist_ok=True)
    root=args.workspace.resolve()/("CHR-R97-fpga-"+args.mode+"-"+uuid.uuid4().hex[:12])
    root.mkdir()
    group={"checkpoint":"CHR-R97","mode":args.mode,"status":"STARTED","cases":[],
           "hardware_qualified":False,"device_calls":0,"firmware_loaded":False,
           "created_utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
    report=root/"R97-batch-report.json"; base.save_report(report,group)
    print("R97 BUILD ONLY — keep Chromatic disconnected. Session:",root,flush=True)
    try:
        git=shutil.which("git")
        if not git: raise ValueError("Git for Windows required")
        gowin=base.resolve_gowin(args.gowin)
        for case in CASES if args.mode=="synth" else ("control",):
            print("\nCASE:",case,flush=True)
            item=run_case(root/case,case,gowin,git,args.source.resolve() if args.source else None)
            group["cases"].append({"case":case,"status":item["status"],"synthesis_total":item.get("synthesis_total")})
            base.save_report(report,group)
            if case=="baseline" and item["status"]=="BLOCKED": break
        group["status"]="REVIEW_REQUIRED" if all(x["status"]=="REPORT_PRESENT_REVIEW_REQUIRED" for x in group["cases"]) else "BLOCKED"
    except Exception as e:
        group["status"]="BLOCKED"; group["error"]=str(e); print("STOP:",e)
    finally:
        base.save_report(report,group)
        print("Finished. Do not flash. Run Collect-R97-Evidence.cmd.",flush=True)
    return int(group["status"]=="BLOCKED")

if __name__=="__main__": raise SystemExit(main())
