"""Offline Gowin synthesis hierarchy comparison. Does not run tools or hardware."""
import argparse
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

REPORT = "source/fpga/esp32t/impl/gwsynthesis/evt1_x2_syn_rsc.xml"
LIMIT = 8 * 1024 * 1024
METRICS = {"Lut":"lut", "Alu":"alu", "Register":"register", "Bsram":"bsram"}


def read_report(path):
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as z:
            matches = [i for i in z.infolist() if i.filename == REPORT]
            if len(matches) != 1 or matches[0].file_size > LIMIT:
                raise ValueError("Missing, duplicate or oversized synthesis resource XML")
            return z.read(matches[0])
    if path.stat().st_size > LIMIT:
        raise ValueError("Oversized synthesis resource XML")
    return path.read_bytes()


def hierarchy(raw):
    if len(raw) > LIMIT or re.search(rb"<!\s*(?:DOCTYPE|ENTITY)\b", raw, re.I):
        raise ValueError("Unsupported XML declaration or report size")
    root = ET.fromstring(raw)
    if root.tag != "Module" or not root.get("name"):
        raise ValueError("Unexpected resource report root")
    rows = {}
    def visit(node, parent=""):
        name = node.get("name")
        if not name or "/" in name:
            raise ValueError("Missing or invalid hierarchy name")
        path = parent + "/" + name if parent else name
        if path in rows:
            raise ValueError("Duplicate hierarchy path: "+path)
        result = {"direct":{}, "total":{}}
        for attr, key in METRICS.items():
            direct = node.get(attr, "0")
            total = node.get("T_"+attr)
            if not direct.isdecimal():
                raise ValueError("Malformed direct resource count")
            if total is None:
                total = direct + "(" + direct + ")"
            match = re.fullmatch(r"(\d+)\((\d+)\)", total)
            if not match or int(match[2]) != int(direct) or int(match[1]) < int(direct):
                raise ValueError("Inconsistent resource count at "+path)
            result["direct"][key] = int(direct)
            result["total"][key] = int(match[1])
        rows[path] = result
        for sub in node.findall("SubModule"):
            visit(sub,path)
    visit(root)
    return rows


def compare(before, after):
    if next(iter(before)) != next(iter(after)):
        raise ValueError("Top modules differ")
    result = {}
    for path in sorted(before.keys() | after.keys()):
        a,b = before.get(path), after.get(path)
        if a is None or b is None:
            result[path] = {"status":"added" if a is None else "removed",
                            "before":a,"after":b}
        else:
            result[path] = {"status":"matched",
                            "direct_delta":{k:b["direct"][k]-a["direct"][k] for k in a["direct"]},
                            "total_delta":{k:b["total"][k]-a["total"][k] for k in a["total"]}}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path)
    p.add_argument("candidate",type=Path,nargs="?")
    a=p.parse_args()
    before=hierarchy(read_report(a.baseline))
    result=before if a.candidate is None else compare(before,hierarchy(read_report(a.candidate)))
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
