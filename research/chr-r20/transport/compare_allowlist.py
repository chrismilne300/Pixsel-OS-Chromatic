#!/usr/bin/env python3
"""Optional cross-check with independent R20 metadata planner; no build coupling."""
import pathlib,sys,importlib.util
r16=pathlib.Path(sys.argv[1]).resolve()
planner=pathlib.Path(sys.argv[2]).resolve()
sys.path[:0]=[str(r16),str(r16/"diagnostics")]
from r16_catalogue import make
from chr_r06_fat32_model import FixtureMedia
from frame_transport import FixtureChannel
spec=importlib.util.spec_from_file_location("r20_metadata_planner",planner)
m=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=m
spec.loader.exec_module(m)
for mbr in (False,True):
    cap,sectors,meta=make(32,mbr)
    ch=FixtureChannel(cap,sectors,meta["fault_lba"])
    rows,planned,pair_count=m.plan(FixtureMedia(cap,sectors),"mbr" if mbr else "superfloppy")
    # Test full capacity including unused data and file clusters, not just listed keys.
    accepted=[lba for lba in range(cap) if ch.allowed(lba)]
    assert planned==accepted
    assert not ch.allowed(-1) and not ch.allowed(cap)
    assert ch.opened==ch.closed==0
    print("ALLOWLIST_MATCH", "mbr" if mbr else "superfloppy",
          "count",len(accepted),"exact",accepted,"planned_pairs",pair_count)
