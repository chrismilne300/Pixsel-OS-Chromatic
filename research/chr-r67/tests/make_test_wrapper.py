from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
t=(root/'candidate/top.v').read_text()
s=t.index('    wire cartridge_ready;')
e=t.index('    emu_system_top u_emu_system_top(',s)
block=t[s:e]
assert block.count("assign CART_PWR_EN = 1'b0;")==1
assert block.count("assign CART_CTRL_OE = 1'b0;")==1
assert block.count("assign cartridge_ready = 1'b0;")==1
assert block.count("assign core_cart_d_in = 8'b0;")==1
assert block.count(".cartridge_enable(1'b0)")==1
assert block.count(".CART_PWR_EN()")==1
assert block.count(".CART_CTRL_OE()")==1
assert 'cartio_' not in block
assert 'cartio_enabled' not in t
assert t.count('.reset(CARTIO_STREAM_RESET)')==1
assert t.count('.cartio_stream_reset(CARTIO_STREAM_RESET)')==1
u=(root/'candidate/usbuvcuart_top.v').read_text()
assert u.count('assign cartio_stream_reset = RESET_IN | usb_busreset;')==1
assert '(cartio_txfifo_free >= 13\'d4)' in u
# Build a wrapper around the actual unchanged top-level island fragment.
header='''module r67_isolation(
input hClk, lock_o, VERSION_DET,
inout [15:0] CART_A, inout [7:0] CART_D,
inout CART_RST, CART_AUDIN,
output CART_CLK, CART_CS, CART_RD, CART_WR, CART_DATA_DIR_E,
output CART_CTRL_OE, CART_PWR_EN,
output ready, output [7:0] data_in
);
'''
suffix='''assign ready=cartridge_ready;
assign data_in=core_cart_d_in;
endmodule
'''
Path(sys.argv[1]).write_text(header+block+suffix)
print('R67 source connectivity and exact isolation wrapper PASS')
# Extract actual endpoint FIFO, reset and backpressure wiring; omit the upstream
# USB controller and PHY. This validates byte transport, not physical USB.
start=u.index('    logic [12:0] cartio_txfifo_count;')
end=u.index('    // (command, arg) repeated;',start)
fragment=u[start:end]
header2='''module r67_transport(
    input pClk, RESET_IN, usb_busreset,
    input cartio_rxval, input [7:0] usb_rxdat,
    input usb_rxpktval, usb_rxact,
    input cartio_txpop, usb_txpktfin, cartio_txact,
    output cartio_rxfifo_rxrdy, output [7:0] cartio_txdat,
    output [12:0] tx_count, tx_free, rx_count,
    output cartio_stream_reset
);
    wire cartio_tx_dval, cartio_tx_flush, cartio_rx_rdy, cartio_rx_dval;
    wire [7:0] cartio_tx_data, cartio_rx_data;
    assign cartio_stream_reset = RESET_IN | usb_busreset;
'''
footer2=''' 
    cartio_top #(.PARTIAL_TIMEOUT_CYCLES(64)) parser (
        .clk(pClk),.reset(cartio_stream_reset),
        .rx_ready(cartio_rx_rdy),.rx_valid(cartio_rx_dval),.rx_data(cartio_rx_data),
        .tx_flush(cartio_tx_flush),.tx_valid(cartio_tx_dval),.tx_data(cartio_tx_data));
    assign tx_count=cartio_txfifo_count;
    assign tx_free=cartio_txfifo_free;
    assign rx_count=cartio_rxfifo_count;
endmodule
'''
with Path(sys.argv[1]).open('a') as f:f.write(header2+fragment+footer2)
