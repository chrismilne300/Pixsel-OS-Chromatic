import json, os, tempfile, unittest, subprocess, shutil
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import build_r96 as r

def raw():
    return json.dumps(r.BASELINE, indent=2).encode()

def log(p):
    opts=dict(replicate_resources=int(p["replicate"]), route_option=1, timing_driven=1,
              map_option=1, ireg_in_iob=1, oreg_in_iob=1, ioreg_in_iob=1, clock_route_order=1,
              correct_hold_violation=1, route_maxfan=23, inc_place=0, inc_pnr=0)
    opts["co-place_io_registers"]=0
    return "\n".join(f"IDE option: -{k} {v}" for k,v in opts.items())+f"\nPlace option override: {p['place']}\n"

class Tests(unittest.TestCase):
    def test_a_identical(self):
        self.assertEqual(r.config_edit(raw(),r.PROFILES["A"]),raw())
    def test_b_one_boolean(self):
        self.assertEqual(r.config_edit(raw(),r.PROFILES["B"]),raw().replace(b'"Replicate_Resources": true',b'"Replicate_Resources": false'))
        self.assertEqual(r.PROFILES["B"]["place"],2)
    def test_wrong_config(self):
        with self.assertRaisesRegex(RuntimeError,"baseline"):
            r.config_edit(raw().replace(b'"Route_Option": "1"',b'"Route_Option": "0"'),r.PROFILES["A"])
    def test_duplicate_boolean(self):
        with self.assertRaisesRegex(RuntimeError,"exactly one"):
            r.config_edit(raw().replace(b'"Replicate_Resources": true,',b'"Replicate_Resources": true, "Replicate_Resources": true,'),r.PROFILES["B"])
    def test_pinned_config_required(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); p=root/r.CONFIG; p.parent.mkdir(parents=True); p.write_bytes(raw())
            with self.assertRaisesRegex(RuntimeError,"pinned blob"):
                r.apply_experiment(root,r.PROFILES["B"])
            self.assertEqual(p.read_bytes(),raw())
    def test_log_valid(self):
        for p in r.PROFILES.values(): r.verify_option_log(r.log_summary(log(p)),p)
    def test_log_wrong(self):
        with self.assertRaisesRegex(RuntimeError,"option log"):
            r.verify_option_log(r.log_summary(log(r.PROFILES["B"])),r.PROFILES["A"])
    def test_log_duplicate_override(self):
        with self.assertRaisesRegex(RuntimeError,"option log"):
            r.verify_option_log(r.log_summary(log(r.PROFILES["A"])+"Place option override: 1\n"),r.PROFILES["A"])
    def test_unrouted_rejected(self):
        s=r.log_summary(log(r.PROFILES["A"])+"ERROR  (PR0004) : There are total 2233 unrouted nets\n")
        self.assertEqual(s["unrouted_nets_reported"],2233)
        with self.assertRaisesRegex(RuntimeError,"unrouted"): r.verify_option_log(s,r.PROFILES["A"])
    def test_preflight_failure(self):
        with tempfile.TemporaryDirectory() as t,patch.object(r.base,"resolve_gowin",side_effect=RuntimeError("test missing compiler")):
            self.assertEqual(r.main(["A","--workspace",t]),1)
            x=json.loads(next(Path(t).glob("*/R96-build-report.json")).read_text())
            self.assertFalse(x["compilation_attempted"]); self.assertEqual(x["device_calls"],0); self.assertEqual(x["status"],"BLOCKED")
    @unittest.skipUnless(os.getenv("R95_OWNER_ZIP"),"Private owner fixture unavailable")
    def test_actual_owner_log(self):
        with ZipFile(os.environ["R95_OWNER_ZIP"]) as z:
            s=r.log_summary(z.read("logs/gowin.log").decode())
            self.assertEqual(s["unrouted_nets_reported"],2233)
            self.assertEqual(s["options"]["effective_place_option"],"2")
            self.assertEqual(s["options"]["replicate_resources"],"1")
            for p in r.PROFILES.values():
                with self.assertRaises(RuntimeError): r.verify_option_log(s,p)
            with tempfile.TemporaryDirectory() as t:
                p=Path(t)/"rpt"; p.write_bytes(z.read("source/fpga/esp32t/impl/pnr/evt1_x2.rpt.txt"))
                self.assertEqual(r.resources(p)["BSRAM"]["used"],55); self.assertEqual(r.resources(p)["Logic"]["used"],21967)
    @unittest.skipUnless(os.getenv("R96_PINNED_CONFIG"),"Pinned process fixture unavailable")
    def test_exact_config(self):
        p=Path(os.environ["R96_PINNED_CONFIG"]); data=p.read_bytes()
        self.assertEqual(r.base.blob_id(p),next(i["blob"] for i in r.base.M["build_files"] if i["path"]==r.CONFIG))
        self.assertEqual(r.config_edit(data,r.PROFILES["A"]),data)
        self.assertEqual(json.loads(r.config_edit(data,r.PROFILES["B"])),dict(json.loads(data),Replicate_Resources=False))

    @unittest.skipUnless(os.getenv("R96_PINNED_TCL") and os.getenv("R96_PINNED_CONFIG") and shutil.which("tclsh"),"Pinned Tcl fixture / interpreter unavailable")
    def test_pinned_tcl_mock(self):
        tcl=Path(os.environ["R96_PINNED_TCL"]).resolve()
        data=Path(os.environ["R96_PINNED_CONFIG"]).read_bytes()
        expected=next(i["blob"] for i in r.base.M["build_files"] if i["path"]=="fpga/esp32t/build_options.tcl")
        self.assertEqual(r.base.blob_id(tcl),expected)
        for profile in r.PROFILES.values():
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); p=root/"impl/evt1_x2_process_config.json"
                p.parent.mkdir(); p.write_bytes(r.config_edit(data,profile))
                proc=subprocess.run(["tclsh"],input="proc set_option {args} {}\nsource {"+str(tcl)+"}\n",text=True,cwd=root,env=dict(os.environ,GOWIN_PLACE_OPTION=str(profile["place"])),capture_output=True)
                self.assertFalse(proc.stderr,proc.stderr)
                r.verify_option_log(r.log_summary(proc.stdout),profile)

if __name__=="__main__": unittest.main()
