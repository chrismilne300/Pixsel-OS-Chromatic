import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import build_r98 as r
import collect_r98_evidence as collector

def good_log():
    opts=dict(route_option=2,replicate_resources=1,timing_driven=1,map_option=1,
              ireg_in_iob=1,oreg_in_iob=1,ioreg_in_iob=1,clock_route_order=1,
              correct_hold_violation=1,route_maxfan=23,inc_place=0,inc_pnr=0,
              convert_sdp32_36_to_sdp16_18=1)
    opts["co-place_io_registers"]=0
    return "\n".join([f"IDE option: -{k} {v}" for k,v in opts.items()]+[
        "Place option override: 3","GowinSynthesis finish","[90%] Routing Phase 3 completed"])

class TestR98(unittest.TestCase):
    def test_log_gate(self):
        r.audit_pnr(good_log())
        for invalid in [good_log().replace("override: 3","override: 2"),
                        good_log().replace("-route_option 2","-route_option 1"),
                        good_log().replace("-replicate_resources 1","-replicate_resources 0"),
                        good_log().replace("[90%] Routing Phase 3 completed",""),
                        good_log()+"\nERROR (PR0004) : total 10 unrouted nets",
                        good_log()+"\nERROR (RP0006) : too much logic"]:
            with self.assertRaises((ValueError,RuntimeError)): r.audit_pnr(invalid)
    def test_route_only(self):
        raw=json.dumps(r.prior.BASELINE,indent=2).encode()
        self.assertEqual(json.loads(r.r97.pinned_edit(r.prior.CONFIG,raw,"control")),
                         dict(r.prior.BASELINE,Route_Option="2"))
        for path in (r.r97.BUILD,r.r97.TMEM,r.r97.LINE,r.r97.crc_share.INPUT_PATH):
            self.assertEqual(r.r97.pinned_edit(path,b"unchanged RTL or build", "control"),b"unchanged RTL or build")
    def test_preflight_failure_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)/"CHR-R98-fpga-fixture"
            with patch.object(r.shutil,"which",return_value=None),patch.object(r.base,"run_logged") as launch:
                out=r.run(work,Path(d)/"gw_sh.exe")
                launch.assert_not_called()
            self.assertEqual(out["status"],"BLOCKED")
            self.assertFalse(out["compilation_attempted"])
            self.assertEqual(out["device_calls"],0)
            self.assertEqual(json.loads((work/"R98-build-report.json").read_text())["status"],"BLOCKED")
    def test_failed_compilation_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"CHR-R98-fpga-fixture"; root.mkdir()
            (root/"R98-build-report.json").write_text(json.dumps(dict(checkpoint="CHR-R98",status="BLOCKED")))
            (root/"logs").mkdir(); (root/"logs/gowin.log").write_text("ERROR (PR0004)")
            folder=root/"source/fpga/esp32t/impl/pnr"; folder.mkdir(parents=True)
            (folder/"evt1_x2.rpt.txt").write_text("Logic | 21967/23040")
            (folder/"evt1_x2.fs").write_bytes(b"not for shipping")
            (folder/"evt1_x2.bin").write_bytes(b"not for shipping")
            archive,n,missing=collector.collect(root,Path(d))
            self.assertEqual(n,3)
            self.assertTrue(any("gwsynthesis" in m for m in missing))
            with ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                idx=json.loads(z.read("R98-evidence-index.json"))
                self.assertFalse(idx["firmware_included"])
                for row in idx["original_files"]:
                    self.assertEqual(hashlib.sha256(z.read(row["path"])).hexdigest(),row["sha256"])
                self.assertFalse(any(s.endswith((".bin",".fs")) for s in z.namelist()))
    def test_live_build_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"CHR-R98-fpga-fixture"; root.mkdir()
            (root/"R98-build-report.json").write_text(json.dumps(dict(checkpoint="CHR-R98",status="STARTED")))
            with self.assertRaises(ValueError): collector.collect(root,Path(d))
if __name__=="__main__": unittest.main()
