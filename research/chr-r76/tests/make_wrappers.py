#!/usr/bin/env python3
"""Extract literal R76 RTL cones; no replacement behaviors for these cones."""
from pathlib import Path
import sys
patch=Path(sys.argv[1]); output=Path(sys.argv[2]); t=(patch/'top.v').read_text();u=(patch/'usbuvcuart_top.v').read_text()
def section(s,a,b): return s[s.index(a):s.index(b,s.index(a))]
# Use stock-pad R76 cart isolation with the exact top fragment.
iso=section(t,"    reg [1:0] cartridge_reset_sync","    emu_system_top u_emu_system_top")
header="""module r67_isolation(input hClk, lock_o, VERSION_DET,
output [15:0] CART_A,inout [7:0] CART_D,inout CART_RST,input CART_AUDIN,
output CART_CLK,CART_CS,CART_RD,CART_WR,CART_DATA_DIR_E,CART_CTRL_OE,CART_PWR_EN,ready,output [7:0] data_in);
wire cartridge_ready; wire [7:0] core_cart_d_in;
"""
out=header+iso+"assign ready=cartridge_ready; assign data_in=core_cart_d_in;\nendmodule\n"
boot=section(t,"    // CHR-R71: no USB serial","    wire clk24;")
out+="""module r71_boot(input gClk,lock_o, output ESP32_EN, output ESP32_IO0,ESP32_MCU_D4);
"""+boot+"endmodule\n"
rst=section(u,"    // Async assertion, two PHY-clock", "    wire [7:0] endpt0_dat;")
out+="""module r71_usb_reset(input pClk,pll_locked,ERST, output RESET_IN);
wire RESET_N=pll_locked&~ERST; reg [7:0] rst_cnt;
"""+rst+"endmodule\n"
mux=section(u,"    // CHR-R71: keep EP0","    /* Handle Set Interface")
# EP0 local-class replies are modeled inputs; no encrypted USB IP is simulated.
transport=section(u,"    wire cartio_block /* synthesis syn_keep=1 */;", "\nendmodule\n")
out+="""module r71_transport(input pClk,RESET_IN,PHY_RESET,usb_busreset,usb_online,usb_suspend,usb_highspeed,
input [3:0] endpt_sel,input usb_rxval,input [7:0] usb_rxdat,
input usb_rxpktval,usb_rxact,usb_txpop,usb_txpktfin,usb_txact,
output usb_rxrdy,output [7:0] usb_txdat,output [11:0] usb_txdat_len,
output usb_txcork,usb_txval,output [12:0] tx_count,tx_free,rx_count,output cartio_stream_reset);
localparam EP_CTRL=4'd0,EP_CARTIO=4'd6;
wire [7:0] endpt0_dat=8'hcc;wire [11:0] endpt0_txlen=12'd1;
wire cuart_txval=1'b1,cuvc_txval=1'b0,cuac_txval=1'b0; wire endpt0_send;
wire [7:0] cartio_txdat;reg [11:0] cartio_txdat_len;reg cartio_txcork;
wire cartio_tx_flush,cartio_tx_dval,cartio_rx_rdy,cartio_rx_dval;
wire [7:0] cartio_tx_data,cartio_rx_data;
"""+mux+transport+"""
cartio_top #(.PARTIAL_TIMEOUT_CYCLES(64)) parser (
 .clk(pClk),.reset(cartio_stream_reset),.rx_ready(cartio_rx_rdy),
 .rx_valid(cartio_rx_dval),.rx_data(cartio_rx_data),
 .tx_flush(cartio_tx_flush),.tx_valid(cartio_tx_dval),.tx_data(cartio_tx_data));
assign tx_count=cartio_txfifo_count;assign tx_free=cartio_txfifo_free;assign rx_count=cartio_rxfifo_count;
endmodule
"""
output.write_text(out)
