"""Exact R17 fixture generation recipe (unchanged fixture layout)."""
from functools import lru_cache
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent/"chr-r16"/"fs"))
import r16_catalogue as r
def make_fixture(case=0):
    if case not in (0,1,2): raise ValueError("Expected fixture case 0, 1 or 2")
    r.verify_pins()
    mbr,cycle=((False,False),(True,False),(True,True))[case]
    cap,s,meta=r.make(32,mbr,cycle)
    gb,gbc,nested,gb_end=meta["dir_ids"]
    rows=[r.entry(b'.          ',0x10,gbc,fat32=True),r.entry(b'..         ',0x10,2,fat32=True),r.entry(b'COLOUR  GBC',0x20,46,32768,True)]
    for j in range(1,12):rows.append(r.entry(('ITEM%04dGB '%j).encode(),0x20,46,32768+j,True))
    s[meta["fault_lba"]]=r.sector(rows)
    snap,n=r.verify_fixture(cap,s,meta,True,mbr)
    return cap,snap,meta
