"""Offline source-manifest qualification only. Never runs Gowin or touches USB."""
import collections
import hashlib
import json
import pathlib
import sys
import subprocess
import xml.etree.ElementTree as ET

PINS = {
    "build.tcl": "e410899c2d8c94f41429e85549fc107ebb962191",
    "build_options.tcl": "d55b515d9e3dc7d8f0f8b22a8c2e8e6ace0dd41b",
    "evt1_x2.gprj": "cfef667942f39dce6e2e6c9d56280cd80401fb78",
    "impl/evt1_x2_process_config.json": "51cd9aba0479e8ab0bea4629bffc2c6d9e4f8273",
}
UPSTREAM_COMMIT = "dced03649d4f5accd95847531180d1219d0ba937"
SUBMODULE_COMMIT = "44f43d5797cf6e67480c156b47974d6f1ca9ce4a"
TREE_HASHES = {
    "upstream.json": "243fb1155ceb57782dbf9345a9eace5a377c3269fdf66a587719546435b31e28",
    "submodule.json": "264cdf7f9b8153f4760c31e1683ddd80bd35898f0500e002f358ae4b86720598",
}
EXPECTED_DEVICE = "GW5A-EV25UG256CC1/I0"
EXPECTED_COUNTS = {"verilog": 61, "vhdl": 23, "cst": 1, "sdc": 1, "other": 1}

def blob_hash(path):
    b = path.read_bytes()
    return hashlib.sha1(("blob %d\0" % len(b)).encode() + b).hexdigest()

def tree_paths(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == TREE_HASHES[path.name], "retained tree snapshot hash mismatch"
    tree = json.loads(path.read_text())
    assert tree["truncated"] is False, "truncated Git tree"
    return {v["path"]: v["sha"] for v in tree["tree"] if v["type"] == "blob"}

def audit(root, log=None, checkout=None):
    if not __debug__:
        raise RuntimeError("audit disabled under python -O")
    src = root / "esp32t"
    assert all(blob_hash(src / p) == h for p, h in PINS.items()), "source pin mismatch"
    doc = ET.fromstring((src / "evt1_x2.gprj").read_text().split("\n", 1)[1])  # Gowin uses an XML version="1" declaration
    device = doc.find("Device")
    assert device is not None and device.attrib == {"name": "GW5A-25A", "pn": EXPECTED_DEVICE}, "device mismatch"
    files = [(f.attrib["type"].split(".")[1], f.attrib["path"])
             for f in doc.findall("./FileList/File") if f.attrib["enable"] == "1"]
    assert len(files) == 87 and len({p for _, p in files}) == 87, "source manifest count/duplicates"
    assert dict(collections.Counter(t for t, _ in files)) == EXPECTED_COUNTS, "source kind count mismatch"
    trace = (log or (root / "mock_gowin.log")).read_text().splitlines()
    lines = [line.split("|", 3)[2:] for line in trace if line.startswith("ADDFILE|-type|")]
    assert [tuple(x) for x in lines] == files, "XML/Tcl order or files mismatch"
    assert [l for l in trace if l.startswith("DEVICE|")] == [f"DEVICE|{EXPECTED_DEVICE}|-device_version|A"], "Tcl device mismatch"
    options = [line.split("|", 2)[1:] for line in trace if line.startswith("OPTION|")]
    assert len(options) == 54 and len({o[0] for o in options}) == 54, "option count/duplicate"
    opts = dict(options)
    assert opts["-top_module"] == "top", "wrong top"
    assert opts["-cst_warn_to_error"] == "1", "physical warnings not errors"
    assert opts["-use_jtag_as_gpio"] == "0", "JTAG repurposed"
    assert [l for l in trace if l.startswith("RUN|")] == ["RUN|all"], "unexpected compile call trace"
    upstream, submodule = tree_paths(root / "upstream.json"), tree_paths(root / "submodule.json")
    sub_prefix = "src/Gameboy_MiSTer/"
    subs = [p for _, p in files if p.startswith(sub_prefix)]
    assert len(subs) == 8 and all(p[len(sub_prefix):] in submodule for p in subs), "submodule file missing"
    assert all("esp32t/" + p in upstream for _, p in files if not p.startswith(sub_prefix)), "upstream file missing"
    checked_sources = 0
    if checkout is not None:
        checkout = checkout.resolve(strict=True)
        sub_checkout = checkout / "esp32t" / sub_prefix
        for path, commit in [(checkout, UPSTREAM_COMMIT), (sub_checkout, SUBMODULE_COMMIT)]:
            # No build scripts or repository hooks; only read Git identity and status.
            assert subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip() == commit, "checkout commit mismatch"
            assert not subprocess.check_output(["git", "-C", str(path), "-c", "core.fsmonitor=false", "status", "--porcelain", "--untracked-files=all"], text=True).strip(), "checkout is dirty"
        for p, h in PINS.items():
            assert blob_hash(checkout / "esp32t" / p) == h, "actual checkout project input mismatch"
        for _, p in files:
            expected = (submodule[p[len(sub_prefix):]] if p.startswith(sub_prefix) else upstream["esp32t/" + p])
            assert blob_hash(checkout / "esp32t" / p) == expected, "actual checkout source blob mismatch: " + p
            checked_sources += 1
    return {"mode":"OFFLINE_MANIFEST_ONLY","files":len(files),"types":EXPECTED_COUNTS,
            "options":len(options),"submodule_files":len(subs),"device":EXPECTED_DEVICE,"revision":"A",
            "full_checkout_sources_verified":checked_sources,
            "full_checkout_verified":checkout is not None,
            "synthesis_performed":False,"bitstream_generated":False,"device_calls":False}

if __name__ == "__main__":
    print(json.dumps(audit(pathlib.Path(sys.argv[1]), checkout=pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None), indent=2))
