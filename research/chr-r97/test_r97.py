import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
import build_r97 as r
import collect_r97_evidence as collector

class TestR97(unittest.TestCase):
    def test_synth_anchor(self):
        self.assertEqual(r.pinned_edit(r.BUILD,b"source build_options.tcl\nrun all\n","baseline"),b"source build_options.tcl\nrun syn\n")
        with self.assertRaises(ValueError):
            r.pinned_edit(r.BUILD,b"run all\nrun all\n","baseline")
    def test_memory_declarations_only(self):
        for path,case,decl in [(r.TMEM,"tmem",b"reg [11:0] tmem [0:127];"),(r.LINE,"line",b"reg [15:0] lineRam [LINE_DEPTH-1:0];")]:
            raw=b"// pre\n"+decl+b"// post\nalways @(posedge rd_clk) q <= ram[addr];\n"
            result=r.pinned_edit(path,raw,case)
            self.assertEqual(result.replace(r.ATTR,b";"),raw)
            self.assertEqual(r.pinned_edit(path,raw,"baseline"),raw)
    def test_control_route_only(self):
        raw=json.dumps(r.prior.BASELINE,indent=2).encode()
        self.assertEqual(json.loads(r.pinned_edit(r.CONFIG,raw,"control")),dict(r.prior.BASELINE,Route_Option="2"))
    def test_collector_complete_and_excludes_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"CHR-R97-fpga-synth-fixture"; root.mkdir()
            (root/"R97-batch-report.json").write_text(json.dumps(dict(checkpoint="CHR-R97",mode="synth",status="REVIEW_REQUIRED")))
            for case in r.CASES:
                d=root/case; d.mkdir(); (d/"R97-build-report.json").write_text("{}")
                (d/"logs").mkdir(); (d/"logs/gowin.log").write_text("synthesis")
                folder=d/"source/fpga/esp32t/impl/gwsynthesis"; folder.mkdir(parents=True)
                (folder/"evt1_x2_syn_rsc.xml").write_text("<Module/>")
                (folder/"evt1_x2.bin").write_bytes(b"not evidence")
            archive,count,missing=collector.collect(root,Path(tmp))
            self.assertEqual(count,13); self.assertEqual(missing,[])
            with ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                index=json.loads(z.read("R97-evidence-index.json"))
                for row in index["original_files"]:
                    self.assertEqual(hashlib.sha256(z.read(row["path"])).hexdigest(),row["sha256"])
                self.assertFalse(any(n.endswith(".bin") for n in z.namelist()))
    def test_live_batch_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"CHR-R97-fpga-synth-fixture"; root.mkdir()
            (root/"R97-batch-report.json").write_text(json.dumps(dict(checkpoint="CHR-R97",mode="synth",status="STARTED")))
            with self.assertRaises(RuntimeError): collector.collect(root,Path(tmp))
    def test_failed_batch_collects_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"CHR-R97-fpga-synth-fixture"; root.mkdir()
            (root/"R97-batch-report.json").write_text(json.dumps(dict(checkpoint="CHR-R97",mode="synth",status="BLOCKED")))
            _,count,missing=collector.collect(root,Path(tmp))
            self.assertEqual(count,1)
            self.assertEqual(missing,["baseline/","crc/","tmem/","line/"])
if __name__=="__main__": unittest.main()
