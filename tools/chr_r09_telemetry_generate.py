#!/usr/bin/env python3
"""Create simulation-only candidate from the exact official RTL + R08 transform.
No pin/clock/build files, no bitstream, no device writes."""
from hashlib import sha1
from pathlib import Path
import subprocess, sys

def blob(b):
    return sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()

def replace_one(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)

src, base, out, r08 = map(Path, sys.argv[1:])
for n,h in {
    "system_monitor": "3a4dd41a200936095a87cae98665438868d4e175",
    "system_monitor_arbiter":"de4a2d39ed870c1e7b474e4b76ed6398b589442e",
    "uart_packet_wrapper_tx":"40677fef1372b75ba68034b07539af037b975e1e",
    "uart_packet_wrapper_rx":"aca2dbc69b297b19164e48c824f6ae6c737f9db6",
}.items():
    assert blob((src/(n+".sv")).read_bytes()) == h, n
subprocess.run([sys.executable,str(r08),str(src),str(base)],check=True)
out.mkdir(exist_ok=True)
# Retain original RX parser's CRC and state machine. Expose raw 8-bit address
# and original declared count to the *new operation only*. Legacy decode is
# intentionally not tightened/redefined; reset clears metadata/valid.
rx=(src/"uart_packet_wrapper_rx.sv").read_text()
rx=replace_one(rx,"module uart_packet_wrapper_rx(","module chr_r09_uart_packet_wrapper_rx(")
rx=replace_one(rx,"    output  reg         rx_data_val\n","    output  reg         rx_data_val,\n    output  reg [7:0]   chr_raw_addr,\n    output  reg [7:0]   chr_declared_count\n")
rx=replace_one(rx,"        if(reset) begin\n            rx_state <= RX_IDLE;\n","        if(reset) begin\n            rx_state <= RX_IDLE;\n            rx_data_val <= 1'b0;\n            chr_raw_addr <= 8'd0;\n            chr_declared_count <= 8'd0;\n")
rx=replace_one(rx,"                         rx_address  <=  uart_rx_data[6:0];","                         rx_address  <=  uart_rx_data[6:0];\n                         chr_raw_addr <= uart_rx_data;")
rx=replace_one(rx,"                         rx_count <= uart_rx_data;","                         rx_count <= uart_rx_data;\n                         chr_declared_count <= uart_rx_data;")
(out/"chr_r09_uart_packet_wrapper_rx.sv").write_text(rx)

# Add one dedicated request channel. When this channel isn't queued,
# preserve the original ten-channel wrap (no unconditional extra slot).
# Only the new refresh bit is reset here; stock reset stays untouched.
arb=(src/"system_monitor_arbiter.sv").read_text()
arb=replace_one(arb,"module system_monitor_arbiter","module chr_r09_system_monitor_arbiter")
arb=replace_one(arb,"                if(channelsNewDataValid[g])","                if(reset && g == NUM_CH-1)\n                    channelsDataRefreshRequest[g] <= 1'd0;\n                else if(channelsNewDataValid[g])")
arb=replace_one(arb,"if(active_channel < NUM_CH - 1)","if(active_channel < NUM_CH - 2 ||\n                   (active_channel == NUM_CH - 2 && channelsDataRefreshRequest[NUM_CH-1]))")
arb=replace_one(arb,"if(next_channel < NUM_CH - 1)","if(next_channel < NUM_CH - 2 ||\n                           (next_channel == NUM_CH - 2 && channelsDataRefreshRequest[NUM_CH-1]))")
(out/"chr_r09_system_monitor_arbiter.sv").write_text(arb)

# Clone the exact R08-generated monitor. Only dedicated channel 10 added.
# The mailbox captures all 14 button/status bits together on acceptance of a
# validated request, not serializer progress. Busy rejects (no ACK, never
# overwrites); completed or older tokens rejected until reset. One pulse to
# the arbiter prevents level-valid duplication after write_done.
mon=(base/"chr_r08_system_monitor.sv").read_text()
mon=replace_one(mon,"module chr_r08_system_monitor(","module chr_r09_system_monitor(")
mon=replace_one(mon,"localparam NUM_CH = 10;","localparam NUM_CH = 11;")
anchor="    reg [13:0] version = {"
mon=replace_one(mon,anchor,'''    // CHR-R09 research channel; never invoked in a deployable image.
    wire [7:0] chr_raw_addr;
    wire [7:0] chr_declared_count;
    reg chr_pending;
    reg chr_request;
    reg [63:0] chr_ticket, chr_last_ticket;
    reg [13:0] chr_snapshot;
    // Exact *wire* address, declared length, stock CRC valid, nonzero
    // strictly-increasing token (unsigned BE bytes in rolling RX low 64).
    wire chr_accept = !reset && !chr_pending && rx_data_val &&
        chr_raw_addr == 8'h0a && chr_declared_count == 8'd8 &&
        rx_data[63:0] != 64'd0 && rx_data[63:0] > chr_last_ticket;
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            chr_pending <= 1'b0;
            chr_request <= 1'b0;
            chr_ticket <= 64'd0;
            chr_last_ticket <= 64'd0;
            chr_snapshot <= 14'd0;
        end else begin
            chr_request <= 1'b0;
            if (chr_pending && write_done && tx_channel == 4'd10)
                chr_pending <= 1'b0;
            if (chr_accept) begin
                chr_ticket <= rx_data[63:0];
                chr_last_ticket <= rx_data[63:0];
                chr_snapshot <= buttons;
                chr_pending <= 1'b1;
                chr_request <= 1'b1;
            end
        end
    end

'''+anchor)
mon=replace_one(mon,"        request_gpd,                                  // Game Palette Data","        chr_request,                                  // correlated snapshot\n        request_gpd,                                  // Game Palette Data")
mon=replace_one(mon,"                              8'd1;","                              (tx_channel == 10) ? 8'd10 : // ticket + snapshot\n                              8'd1;")
entries=[]
for idx in range(8):
    hi=63-8*idx
    entries.append(f"            {{4'd10, 8'd{idx}}}: tx_senddata = chr_ticket[{hi}:{hi-7}];")
entries += ["            {4'd10, 8'd8}: tx_senddata = {2'd0, chr_snapshot[13:8]};",
            "            {4'd10, 8'd9}: tx_senddata = chr_snapshot[7:0];"]
mon=replace_one(mon,"            default:         tx_senddata = 8'd0;", "\n".join(entries)+"\n\n            default:         tx_senddata = 8'd0;")
mon=replace_one(mon,"    system_monitor_arbiter\n","    chr_r09_system_monitor_arbiter\n")
mon=replace_one(mon,"    uart_packet_wrapper_rx u_uart_packet_wrapper_rx\n","    chr_r09_uart_packet_wrapper_rx u_uart_packet_wrapper_rx\n")
mon=replace_one(mon,"        .rx_data_val(rx_data_val)\n","        .rx_data_val(rx_data_val),\n        .chr_raw_addr(chr_raw_addr),\n        .chr_declared_count(chr_declared_count)\n")
(out/"chr_r09_system_monitor.sv").write_text(mon)
print("R09_GENERATOR_PASS exact_stock_four_blob_gates reused_R08 no_bitstream")
