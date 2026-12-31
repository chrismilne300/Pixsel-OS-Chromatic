#!/usr/bin/env python3
"""Mutation checks: altered disposable netlist bytes must be rejected.
Only derived rejection evidence is printed; no altered netlist retained.
"""
import json, subprocess, sys, tempfile
from pathlib import Path
netlist, report, log = map(Path,sys.argv[1:4])
src=netlist.read_bytes()
def replace_once(old,new):
    assert src.count(old)==1,(old,src.count(old))
    return src.replace(old,new,1)
changes={
    'power_enable_high':(b'OBUF CART_PWR_EN_obuf (\r\n    .O(CART_PWR_EN),\r\n    .I(GND)',b'OBUF CART_PWR_EN_obuf (\r\n    .O(CART_PWR_EN),\r\n    .I(VCC)'),
    'control_enable_high':(b'OBUF CART_CTRL_OE_obuf (\r\n    .O(CART_CTRL_OE),\r\n    .I(GND)',b'OBUF CART_CTRL_OE_obuf (\r\n    .O(CART_CTRL_OE),\r\n    .I(VCC)'),
    'address_pad_wrong_oen':(b'TBUF CART_A_15_s0 (\r\n    .O(CART_A[0]),\r\n    .I(GND),\r\n    .OEN(CART_CLK_d)',b'TBUF CART_A_15_s0 (\r\n    .O(CART_A[0]),\r\n    .I(GND),\r\n    .OEN(GND)'),
    'cart_state_initial_one':(b"defparam state_2_s1.INIT=1'b0;",b"defparam state_2_s1.INIT=1'b1;"),
    'rx_pop_bypass':(b"defparam CARTIO_RX_DVAL_s.INIT=4'h8;",b"defparam CARTIO_RX_DVAL_s.INIT=4'hE;"),
    'ping_response_corrupt':(b'INV n313_s5 (\r\n    .O(n313_9),\r\n    .I(CARTIO_RX_DATA[7])',b'INV n313_s5 (\r\n    .O(n313_9),\r\n    .I(CARTIO_RX_DATA[6])')
}
results={}
with tempfile.TemporaryDirectory() as d:
    file=Path(d)/'mutated.vg'
    for name,(old,new) in changes.items():
        file.write_bytes(replace_once(old,new))
        p=subprocess.run([sys.executable,str(Path(__file__).with_name('audit_synth_netlist.py')),str(file),str(report),str(log)],capture_output=True,text=True)
        assert p.returncode!=0 and 'AssertionError' in p.stderr and not p.stdout,name
        results[name]='REJECTED'
print(json.dumps(results,indent=2))
