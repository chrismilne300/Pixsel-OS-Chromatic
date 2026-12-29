#!/usr/bin/env python3
"""Offline comparison only. Takes exact UTF-8 Git blob bytes in a local directory."""
import argparse
import hashlib
import json
import pathlib
import re

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deps", type=pathlib.Path, help="directory with pinned .txt files")
    args = parser.parse_args()
    pins = json.loads(pathlib.Path(__file__).with_name("pins.json").read_text())
    verified = {}
    blobs = {}
    for p in pins:
        name, sha = p["name"], p["sha"]
        raw = (args.deps / (name + ".txt")).read_bytes()
        actual = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if actual != sha:
            raise SystemExit(f"FAIL blob mismatch: {name}")
        blobs[name] = raw.decode("utf-8")
        verified[name] = {"repo":p["repo"], "git_blob":actual,
                          "sha256":hashlib.sha256(raw).hexdigest(), "size":len(raw)}

    def regs(name):
        return sorted(x.upper() for x in re.findall(r'AT\(0x([0-9a-fA-F]+)\)', blobs[name]))
    txt,vgm=regs("txt_regs"),regs("vgm_regs")
    assert txt == vgm == ["BD00","BD01","BD0A"]
    readme=blobs["txt_readme"]
    assert "I tested 2 old clones and they did not work at all." in readme
    assert "works on Everdrive X7" in readme
    assert "License: MIT" in readme
    assert "READ_SINGLE_BLOCK" in blobs["vgm_diskio"]
    assert "Skip trailing bytes in the sector and block CRC" in blobs["vgm_diskio"]
    old=json.loads(blobs["r45_receipt"])
    assert old["physical_access"] is False
    cases=old["results"]
    successes=[c for c in cases if c["fault"] is None]
    faults=[c for c in cases if c["fault"] is not None]
    assert len(cases)==18 and len(successes)==6 and len(faults)==12
    reference=successes[0]["blocked_by_address"]
    assert set(reference)=={"0213","be00","bf00","bf80"}
    assert all(c["blocked_by_address"]==reference for c in successes)
    assert all(c["stream_reads"]==515 and c["copy_writes"]==512 for c in successes)
    assert all(c["effective_cart_writes"]==0 for c in cases)
    assert all(c["copy_writes"]==0 and c["status"]!=0 for c in faults)
    assert all(c["bus_read_sites"]["be00@044a"]==1 for c in successes)
    assert "EPM240T100C5N" in blobs["r34_board"]
    assert "M29W640FT" in blobs["r34_board"]
    assert "W24L01Q-70LE" in blobs["r34_board"]
    assert "same captured file-loading function 0x5111" in blobs["r43_entry"]
    assert "63,596 blocked external store attempts" in blobs["r44_kaico"]
    assert "64/64 deliberately wrong CRCs" in blobs["r44_kaico"]
    print(json.dumps({
        "method":"pinned Git blob verification and prior evidence consistency checks",
        "physical_access":False,"new_hardware_results":0,"verified_blobs":verified,
        "upstream_report":{"X7_success_reported":True,"older_clones_failed_reported":2,
                           "TXTReaderGB_license":"MIT","registers":txt,
                           "VGM_player_reads_CMD17_and_skips_block_CRC":True},
        "R45_prior_fixture":{"owner_capture_sha256":old["rom_sha256"],
                             "cases":len(cases),"successes":len(successes),"faults":len(faults),
                             "blocked_stores_per_success":reference,
                             "stream_reads_per_success":515,"payload_copy_count":512,
                             "site_044a_reads":1,"any_effective_cart_writes":False},
        "conclusion":"X-series register addresses are distinct from captured classic Kaico controller addresses. Upstream X7 driver is not board-qualified on this Kaico. No physical decoder or CRC proof."
    },indent=2))

if __name__=="__main__":
    main()
