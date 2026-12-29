"""Static checks and a hand-transcribed Boolean model; NOT HDL simulation."""
from pathlib import Path
from itertools import product
import json,sys
from read_guard_patch import git_blob,transform,REPLACE
root=Path(sys.argv[1])
raw=(root/"top.v").read_bytes()
cart=(root/"cartio_top.v").read_bytes()
iface=(root/"cartridge_interface.v").read_bytes()
assert git_blob(cart)=="dd7e725d21d7ad893959ae72f9c148c6f47e82c5"
assert git_blob(iface)=="76d7d562608eb333ed4e0892582e80fe594835fd"
assert b"cart_wr <= 1'b0;" in cart and b"cart_enabled <= 1'b0;" in cart
assert b"wire pass_pins = legacy || cartridge_ready;" in iface
assert b"assign CART_WR = pass_pins ? core_wr : !drive_low;" in iface
out=transform(raw)
assert all(old not in out for old,new in REPLACE[1:])
assert all(new in out for old,new in REPLACE)
try:
    transform(raw+b"\n")
except ValueError: pass
else: raise AssertionError("bad pin not rejected")
# At upstream shutdown, cartio lowers WR simultaneously with power request.
# Interface remains RUNNING through synchroniser before POWER_DOWN.
# Model stable RUNNING window relative to a deasserted upstream request.
# This is one allowed digital alignment, not a measured pulse or proof of damage.
sync=(1,1); state="RUNNING"; trace=[]
for cycle in range(4):
    trace.append({"hclk_sample":cycle,"sync":list(sync),"state":state,
                  "power":state=="RUNNING","upstream_nwr":0 if state=="RUNNING" else 1,
                  "guarded_nwr":1})
    old=sync
    sync=(0,old[0])
    if state=="RUNNING" and old[1]==0: state="POWER_DOWN"
assert sum(x["power"] and not x["upstream_nwr"] for x in trace)==3
# Combinational truth table for the proposed guard, upstream interface modeled
# separately. OFF levels preserved (unpowered); no claim of pin voltages.
cases=0
for state,legacy,enabled,aoe,a15,rd,wr,cs,dir_e,clk in product(
        ("OFF","POWER_UP","SETTLE","RUNNING","POWER_DOWN"),*[(0,1)]*9):
    ready=state=="RUNNING"
    power=state in ("POWER_UP","SETTLE","RUNNING")
    allow=enabled and ready and aoe and not a15
    core_rd=rd if allow else 1
    core_wr=1
    core_cs=1
    core_dir=1
    passed=legacy or ready
    drive_low=not legacy and state=="OFF"
    pin_wr=core_wr if passed else int(not drive_low)
    pin_rd=core_rd if passed else int(not drive_low)
    pin_cs=core_cs if passed else int(not drive_low)
    pin_dir=core_dir if passed else int(not drive_low)
    if power: assert pin_wr==pin_cs==pin_dir==1
    if power and not allow: assert pin_rd==1
    if not allow: assert core_rd==1
    cases+=1
address_checks=0
for a in range(65536):
    allow=not bool(a&0x8000)
    assert allow == (a<0x8000)
    address_checks+=1
print(json.dumps({"source_pins":{"top":git_blob(raw),"cartio":git_blob(cart),"interface":git_blob(iface)},
  "patch_anchors":len(REPLACE),"modified_pin_rejected":True,"boolean_model_cases":cases,
  "address_checks":address_checks,"upstream_shutdown_counterexample_model":trace,
  "rtl_simulation":False,"synthesis":False,"bitstream":False,"physical_access":False},indent=2))
