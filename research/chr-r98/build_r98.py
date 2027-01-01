"""CHR-R98: one pinned, unmodified-RTL full routing control. Never loads hardware."""
import argparse, datetime, json, os, re, shutil, sys, uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"chr-r97"),str(HERE.parent/"chr-r96")]
import build_r97 as r97
import build_r96 as prior
import syn_compare
base=prior.base

def audit_pnr(log):
    summary=prior.log_summary(log)
    r97.audit(summary,"control")
    if not summary["routing_phase_3_completed"]:
        raise ValueError("No completed routing phase 3 marker")
    if re.search(r"^\s*ERROR\b",log,re.M):
        raise ValueError("Compiler reported error")
    return summary

def inspect_reports(work,result):
    xml=work/syn_compare.REPORT
    if xml.is_file():
        rows=syn_compare.hierarchy(syn_compare.read_report(xml))
        result["synthesis_total"]=rows[next(iter(rows))]["total"]
        result["synthesis_hierarchy_paths"]=len(rows)
    root=work/"source"
    result["pnr_resources"]=prior.resources(root/"fpga/esp32t/impl/pnr/evt1_x2.rpt.txt")
    log=work/"logs/gowin.log"
    if log.is_file():
        raw=log.read_text(encoding="utf8",errors="replace")
        result["log_summary"]=prior.log_summary(raw)
        result["compiler_error_codes"]=sorted(set(re.findall(r"^\s*ERROR\s*\((\w+)\)",raw,re.M)))

def run(work,gowin_path,local=None):
    work.mkdir(); logs=work/"logs"; logs.mkdir()
    root=work/"source"; receipt=work/"R98-build-report.json"
    result={"checkpoint":"CHR-R98","status":"STARTED","stage":"pnr",
            "created_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "source_commit":base.REV,"compilation_attempted":False,"hardware_qualified":False,
            "device_calls":0,"firmware_loaded":False,"timing_reviewed":False,
            "recovery_qualified":False,"feature_equivalence_verified":False,
            "recipe":{"place":3,"route":2,"replicate_resources":True}}
    base.save_report(receipt,result)
    print("R98 BUILD ONLY — keep Chromatic disconnected. Session:",work,flush=True)
    try:
        git=shutil.which("git")
        if not git: raise ValueError("Git for Windows required")
        gowin=base.resolve_gowin(gowin_path)
        result["compiler_sha256"]=base.sha(gowin)
        base.git_source(git,root,logs,local)
        a,b,c=base.verify_inputs(root)
        result.update(source_verified=True, enabled_fpga_files=a,build_files=b,r94_inputs=c)
        result["edits"]=r97.apply(root,"control")
        if [x["path"] for x in result["edits"]]!=[prior.CONFIG]:
            raise ValueError("Only the pinned route configuration may change")
        result["rtl_edited"]=False; result["compilation_attempted"]=True
        base.save_report(receipt,result)
        log=logs/"gowin.log"
        base.run_logged(base.fpga_command(gowin),root/"fpga/esp32t",log,
                        env=dict(os.environ,GOWIN_PLACE_OPTION="3"))
        audit_pnr(log.read_text(encoding="utf8",errors="replace"))
        result["artifacts"],result["reports"]=base.outputs(root,"fpga")
        for n in ("evt1_x2.pin.html","evt1_x2.rpt.txt"):
            base.record_file(root/"fpga/esp32t/impl/pnr"/n,root)
        result["status"]="REPORT_PRESENT_REVIEW_REQUIRED"
    except (Exception,KeyboardInterrupt) as e:
        result["status"]="BLOCKED"; result["error"]=str(e) or type(e).__name__
        print("STOP:",result["error"],flush=True)
    finally:
        try: inspect_reports(work,result)
        except Exception as e:
            result["status"]="BLOCKED"; result["report_error"]=str(e)
        base.save_report(receipt,result)
        print("Finished. Do not flash. Run Collect-R98-Evidence.cmd.",flush=True)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gowin",type=Path,default=base.GOWIN_DEFAULT)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--workspace",type=Path,default=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"PixselStudios/ChromaticBuilds")
    args=parser.parse_args()
    args.workspace.mkdir(parents=True,exist_ok=True)
    work=args.workspace.resolve()/("CHR-R98-fpga-"+uuid.uuid4().hex[:12])
    result=run(work,args.gowin,args.source.resolve() if args.source else None)
    return int(result["status"]!="REPORT_PRESENT_REVIEW_REQUIRED")

if __name__=="__main__": raise SystemExit(main())
