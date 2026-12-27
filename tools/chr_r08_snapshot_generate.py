#!/usr/bin/env python3
"""Generate disposable candidate on exact official RTL only, no bitstream."""
from hashlib import sha1
from pathlib import Path
import sys
def blob(b):return sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def replace_one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
m=root/"system_monitor.sv";t=root/"uart_packet_wrapper_tx.sv"
assert blob(m.read_bytes())=="3a4dd41a200936095a87cae98665438868d4e175"
assert blob(t.read_bytes())=="40677fef1372b75ba68034b07539af037b975e1e"
tx=t.read_text();tx=replace_one(tx,"module uart_packet_wrapper_tx(","module chr_r08_uart_packet_wrapper_tx(")
tx=replace_one(tx,"    input       [7:0]   tx_senddata\n","    input       [7:0]   tx_senddata,\n    output              chr_snapshot_accept\n")
tx=replace_one(tx,"    reg [7:0] bytecount;",'''    reg [7:0] bytecount;
    // Observation of the exact existing start predicates; no state changes.
    assign chr_snapshot_accept = !reset && !uartDisabled && !uart_tx_busy &&
        write && ((tx_state == TX_SLEEP) ||
                  (tx_state == TX_IDLE && !menuDisabled));''')
mon=m.read_text()
mon=replace_one(mon,"module system_monitor(","module chr_r08_system_monitor(")
anchor="    reg [13:0] version = {"
mon=replace_one(mon,anchor,'''    // Capture a coherent channel-2 payload on actual serializer acceptance,
    // including the closed-menu wake branch. Retain until next acceptance/reset.
    wire chr_snapshot_accept;
    reg [13:0] chr_button_snapshot;
    always @(posedge clk or posedge reset) begin
        if(reset)
            chr_button_snapshot <= 14'd0;
        else if(chr_snapshot_accept && tx_address == 7'd2)
            chr_button_snapshot <= buttons;
    end

'''+anchor)
mon=replace_one(mon,"tx_senddata = {2'd0, buttons[13:8]} ;","tx_senddata = {2'd0, chr_button_snapshot[13:8]} ;")
mon=replace_one(mon,"tx_senddata = buttons[7:0];","tx_senddata = chr_button_snapshot[7:0];")
mon=replace_one(mon,"    uart_packet_wrapper_tx u_uart_packet_wrapper_tx","    chr_r08_uart_packet_wrapper_tx u_uart_packet_wrapper_tx")
mon=replace_one(mon,"        .tx_senddata(tx_senddata)\n","        .tx_senddata(tx_senddata),\n        .chr_snapshot_accept(chr_snapshot_accept)\n")
(out/"chr_r08_uart_packet_wrapper_tx.sv").write_text(tx)
(out/"chr_r08_system_monitor.sv").write_text(mon)
print("R08_SNAPSHOT_GENERATE_PASS exact_source_two_modules_no_bitstream")
