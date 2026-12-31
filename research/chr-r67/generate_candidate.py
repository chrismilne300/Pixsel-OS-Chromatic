#!/usr/bin/env python3
"""Construct reproducible source-only CHR-R67 on exact R65 source; no tools/device calls."""
import hashlib, pathlib, re, sys
root=pathlib.Path(__file__).parent
up=root/'upstream'
out=root/'candidate'
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def pinned(path,sha):
    b=(up/path).read_bytes()
    assert blob(b)==sha,path
    return b.decode('utf-8')
def replace(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b)
def region(t,start,end,new):
    assert t.count(start)==1 and t.count(end)==1,(start,end)
    i=t.index(start);j=t.index(end,i+len(start));return t[:i]+new+t[j:]
top=pinned('esp32t/src/top.v','3092211dcf0b5b713b261d0a7634f26cf8c0918b')
usb=pinned('esp32t/src/rtl/USB/USBUVCUART/usbuvcuart_top.v','dea2f3015e35d44cf4fec0c499a1c1b43a3817d0')
pinned('esp32t/src/rtl/cartio/cartio_top.v','dd7e725d21d7ad893959ae72f9c148c6f47e82c5')
pinned('esp32t/src/rtl/EMU/cartridge_interface.v','76d7d562608eb333ed4e0892582e80fe594835fd')
top=replace(top,'wire       CARTIO_ENABLED;','// CHR-R67: endpoint has no cartridge ownership or enable output.')
top=replace(top,'emulator_was_reset | POWER_ON_FPGA | CARTIO_ENABLED','emulator_was_reset | POWER_ON_FPGA')
top=replace(top,'''    (* syn_preserve = 1 *) reg cartio_enabled;
    (* syn_preserve = 1 *) reg cartio_enabled_d;
    (* syn_preserve = 1 *) reg cartio_emu_lockout;
''','')
top=replace(top,'.reset_n(lock_o & ~cartio_emu_lockout),','.reset_n(lock_o),')
top=region(top,'    // CartIO features (for FlashGBX)','    wire [8:0] MCU_buttons;', '')
# Reuse the upstream OFF-state implementation, but disconnect both owners and hard-tie
# the power, OE, ready, and data paths separately. Same board strap idle behavior.
top=region(top,'    logic cartio_enabled_hclk_d;','    emu_system_top u_emu_system_top(','''    // CHR-R67: hard isolation. No owner, no power, no outward drive requests.
    // Preserve the original idle levels for both board straps via the existing
    // cartridge_interface with every core control constant. Power/OE are tied
    // independently at the top-level rather than relying on the state machine.
    assign CART_PWR_EN = 1'b0;
    assign CART_CTRL_OE = 1'b0;
    assign cartridge_ready = 1'b0;
    assign core_cart_d_in = 8'b0;

    cartridge_interface u_cartridge_interface (
        .clk(hClk),
        .reset_n(cartridge_reset_sync[1]),
        .cartridge_enable(1'b0),
        .version_detect(VERSION_DET),
        .cartridge_ready(),
        .core_a(16'b0),
        .core_clk(1'b1),
        .core_cs(1'b1),
        .core_rd(1'b1),
        .core_wr(1'b1),
        .core_d_out(8'b0),
        .core_d_in(),
        .core_data_dir_e(1'b1),
        .CART_A(CART_A),
        .CART_CLK(CART_CLK),
        .CART_CS(CART_CS),
        .CART_RD(CART_RD),
        .CART_WR(CART_WR),
        .CART_D(CART_D),
        .CART_RST(CART_RST),
        .CART_DATA_DIR_E(CART_DATA_DIR_E),
        .CART_CTRL_OE(),
        .CART_PWR_EN(),
        .core_a_oe(1'b0),
        .core_rst(1'b0),
        .core_rst_oe(1'b0),
        .core_audio(1'b0),
        .core_audio_oe(1'b0),
        .CART_AUDIO(CART_AUDIN)
    );

''')
top=replace(top,'    wire       CARTIO_TX_FLUSH;','    wire       CARTIO_STREAM_RESET;\n    wire       CARTIO_TX_FLUSH;')
top=replace(top,'        ,.cartio_tx_flush(CARTIO_TX_FLUSH)','        ,.cartio_stream_reset(CARTIO_STREAM_RESET)\n        ,.cartio_tx_flush(CARTIO_TX_FLUSH)')
top=replace(top,'''    always @(posedge xClk) begin
        cartio_enabled_d <= CARTIO_ENABLED;
        cartio_enabled <= cartio_enabled_d;
    end
    assign cartio_emu_lockout = cartio_enabled;
''','')
top=region(top,'    wire cartio_activity_led;','    UART2\n','''    // Identity endpoint does not change console LEDs or emulator ownership.
    always @(*) begin
        LED_Green = monitor_LED_Green;
        LED_Red = monitor_LED_Red;
        LED_Yellow = monitor_LED_Yellow;
        LED_White = monitor_LED_White;
    end

''')
top=region(top,'    // Cartridge IO for use with FlashGBX','endmodule','''    // CHR-R67: identity-only endpoint, no cartridge ports.
    cartio_top u_cartio(
        .clk(PHY_CLKOUT),
        .reset(CARTIO_STREAM_RESET),
        .rx_ready(CARTIO_RX_RDY),
        .rx_valid(CARTIO_RX_DVAL),
        .rx_data(CARTIO_RX_DATA),
        .tx_flush(CARTIO_TX_FLUSH),
        .tx_valid(CARTIO_TX_DVAL),
        .tx_data(CARTIO_TX_DATA)
    );

''')
# Keep exact original USB FIFO/PHY. Reset all endpoint framing with bus reset.
usb=replace(usb,'    input               cartio_tx_flush,','    output              cartio_stream_reset,\n    input               cartio_tx_flush,')
usb=replace(usb,'    //====== Support for Cartridge IO (fredemmott)','''    //====== Support for Cartridge IO (fredemmott); CHR-R67 identity-only
    assign cartio_stream_reset = RESET_IN | usb_busreset;''')
usb=replace(usb,'assign cartio_rxfifo_pop = (cartio_rxfifo_count > 12\'d0) && cartio_rx_rdy;',
'''// Leave room for the registered one-byte response and an in-flight write.
    assign cartio_rxfifo_pop = !cartio_stream_reset &&
        (cartio_rxfifo_count > 13'd0) && cartio_rx_rdy &&
        (cartio_txfifo_free >= 13'd4);''')
usb=replace(usb,'if (RESET_IN) begin\n            cartio_tx_since_flush', 'if (cartio_stream_reset) begin\n            cartio_txact_d <= 1\'b0;\n            cartio_tx_since_flush')
# Explicitly reset the RX command phase tracker and cork on reset.
usb=replace(usb,'if (~cartio_rxact) begin\n            cartio_rx_count','if (cartio_stream_reset || ~cartio_rxact) begin\n            cartio_rx_count')
usb=replace(usb,'if (cartio_txact) begin\n            // We MUST NOT cork','if (cartio_stream_reset) begin\n            cartio_txcork <= 1\'b1;\n        end else if (cartio_txact) begin\n            // We MUST NOT cork')
for name,contents in [('top.v',top),('usbuvcuart_top.v',usb)]:
    (out/name).write_bytes(contents.encode('utf-8'))
print('R67 exact-source reconstruction PASS')
