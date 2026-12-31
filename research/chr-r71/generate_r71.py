#!/usr/bin/env python3
"""Exact, reviewable R71 transformations from the pinned R67A source + stock monitor.
No device or bitstream operation."""
import argparse, hashlib, json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("r67a",type=Path);p.add_argument("monitor",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=True)
def read(path,sha):
    b=path.read_bytes(); assert hashlib.sha256(b).hexdigest()==sha, path
    return b.decode()
def rep(s,old,new):
    assert s.count(old)==1,(old[:100],s.count(old))
    return s.replace(old,new,1)
def span(s,start,end,new):
    assert s.count(start)==1 and s.count(end)==1,(start,end)
    i=s.index(start);j=s.index(end,i)
    return s[:i]+new+s[j:]
def save(name,s): (a.output/name).write_bytes(s.encode())
t=read(a.r67a/'top.v','74aeac0771a12bf530bf10a5257be4a3938051b570e311901a96579ddabc18f2')
t=rep(t,'output reg          ESP32_EN,','output reg          ESP32_EN = 1\'b0,')
t=rep(t,'output reg          ESP32_IO0,','output              ESP32_IO0,')
t=rep(t,'output  reg         ESP32_MCU_D4,','output              ESP32_MCU_D4,')
t=span(t,'    reg UART_TXD;','    wire clk24;',"""    // CHR-R71: no USB serial, DTR or RTS route to MCU pins.
    // Keep the native delayed boot on gClk; main PLL loss asserts reset.
    // IO0 and the external UART RX input always remain at normal-boot idle.
    assign ESP32_IO0 = 1'b1;
    assign ESP32_MCU_D4 = 1'b1;
    wire PHY_CLKOUT;
    reg [1:0] esp_boot_release = 2'b00;
    reg [11:0] ESP_BOOT_DELAY_COUNTER = 0;
    reg [7:0] ESP_BOOT_DELAY_SHIFT = 0;
    always @(posedge gClk or negedge lock_o) begin
        if (!lock_o) esp_boot_release <= 2'b00;
        else esp_boot_release <= {esp_boot_release[0], 1'b1};
    end
    always @(posedge gClk or negedge lock_o) begin
        if (!lock_o) begin
            ESP_BOOT_DELAY_COUNTER <= 0;
            ESP_BOOT_DELAY_SHIFT <= 0;
            ESP32_EN <= 1'b0;
        end else if (!esp_boot_release[1]) begin
            ESP_BOOT_DELAY_COUNTER <= 0;
            ESP_BOOT_DELAY_SHIFT <= 0;
            ESP32_EN <= 1'b0;
        end else begin
            ESP_BOOT_DELAY_COUNTER <= ESP_BOOT_DELAY_COUNTER + 1'b1;
            if (ESP_BOOT_DELAY_COUNTER == 0) begin
                ESP_BOOT_DELAY_SHIFT <= {ESP_BOOT_DELAY_SHIFT[6:0], 1'b1};
                ESP32_EN <= ESP_BOOT_DELAY_SHIFT[7];
            end
        end
    end

""")
t=span(t,'        .usblocked(usblocked),','        .usb_dxp_io(usb_dxp_io),',"""        .usblocked(),
        .debugs(debugs),
""")
save('top.v',t)
u=read(a.r67a/'usbuvcuart_top.v','ebfbbd52b25881db3b38c7e10721f4eab141899eb3e8425c340605cfb432957c')
u=span(u,'    input               hClk,','    output  [7:0]       debugs,', '')
u=span(u,'    wire        uart_rxrdy;','    wire usb_busreset;','')
u=span(u,'    //==============================================================\n    //      Synchronous reset,','    logic [7:0]  cartio_txdat;',"""    // Async assertion, two PHY-clock samples before a 32-cycle
    // startup hold. No other main-console clock enters this module.
    reg [1:0] reset_release = 2'b00;
    always @(posedge pClk or negedge RESET_N) begin
        if (!RESET_N) reset_release <= 2'b00;
        else reset_release <= {reset_release[0], 1'b1};
    end
    localparam RESET_LEN = 32;
    assign RESET_IN = !RESET_N || !reset_release[1] || rst_cnt < RESET_LEN;
    always @(posedge pClk or negedge RESET_N) begin
        if (!RESET_N) rst_cnt <= 8'd0;
        else if (!reset_release[1]) rst_cnt <= 8'd0;
        else if (rst_cnt < RESET_LEN) rst_cnt <= rst_cnt + 8'd1;
    end

    wire [7:0] endpt0_dat;
    wire [11:0] endpt0_txlen;
    wire endpt0_send;

""")
u=span(u,'    localparam EP_VC =','    wire        cuart_txval;',"""    localparam EP_CARTIO = 4'd6;

""")
u=span(u,'    /* Right, assuming endpt_sel','    /* Handle Set Interface for sub-blocks */',"""    // CHR-R71: keep EP0's local class replies for composite enumeration,
    // but never move bytes on any serial/audio/video data endpoint.
    // EP6 only, common permit/reset for the two FIFOs and parser.
    assign endpt0_send = cuart_txval | cuvc_txval | cuac_txval;
    wire cartio_selected = endpt_sel == EP_CARTIO;
    wire cartio_permit = !cartio_stream_reset;
    assign usb_txdat = (endpt_sel == EP_CTRL) ? endpt0_dat :
                       (cartio_selected && cartio_permit) ? cartio_txdat : 8'd0;
    assign usb_txval = (endpt_sel == EP_CTRL) && !RESET_IN ? endpt0_send : 1'b0;
    assign usb_txdat_len = (endpt_sel == EP_CTRL) ? endpt0_txlen :
                           (cartio_selected && cartio_permit) ? cartio_txdat_len : 12'd0;
    assign usb_txcork = (endpt_sel == EP_CTRL) ? 1'b0 :
                        (cartio_selected && cartio_permit) ? cartio_txcork : 1'b1;
    wire cartio_rxfifo_rxrdy;
    assign usb_rxrdy = (endpt_sel == EP_CTRL) ? !RESET_IN :
                       (cartio_selected && cartio_permit) ? cartio_rxfifo_rxrdy : 1'b0;
    wire cartio_txact = cartio_selected && cartio_permit && usb_txact;
    wire cartio_txpop = cartio_selected && cartio_permit && usb_txpop;
    wire cartio_rxact = cartio_selected && cartio_permit && usb_rxact;
    wire cartio_rxval = cartio_rxact && usb_rxval;
    wire cartio_txcommit = cartio_selected && cartio_permit && usb_txpktfin;
    wire cartio_rxcommit = cartio_selected && cartio_permit && usb_rxpktval;
    wire [3:0] iso_pid_data = 4'b0011;

    logic [15:0] desc_strmux_addr;
    logic [15:0] desc_strmux_len;

""")
# Keep standard class control compatibility, reset together on bus reset.
for name in ('uart_interface','uac_interface','uart_if_ctrl','uac_if_ctrl'):
    u=rep(u,name+'(\n        .RESET_IN(RESET_IN),',name+'(\n        .RESET_IN(RESET_IN | usb_busreset),')
u=rep(u,'            ,.VERSIONBCD  (16\'h0200)','            ,.VERSIONBCD  (16\'h0271)\n            ,.PRODUCTSTR ("PIXSEL R71 ID (DEBUG)")\n            ,.PRODUCTSTR_LEN (21)')
u=rep(u, '    wire [63:0] serial;','    wire [63:0] serial = 64\'d0;')
u=rep(u,'        ,.playerNum              (playerNum)','        ,.playerNum              (8\'d0)')
u=rep(u,'        if (RESET_IN) begin\n            hdr_len <= 0;','        if (RESET_IN | usb_busreset) begin\n            hdr_len <= 0;\n            bmRequestType <= 0;\n            bRequest <= 0;\n            wValue <= 0;\n            wIndex <= 0;\n            wLength <= 0;\n            cdata_ofs <= 0;')
u=span(u,'    wire capture_reset =','    logic [12:0] cartio_txfifo_count;',"""    assign debugs = 8'd0;
    // The PHY/controller IP reports online/suspend/bus-reset in pClk.
    // Await two consecutive idle cycles after any block. Immediate gate
    // closure plus shared synchronous state clear: no half-command survives.
    wire cartio_block = RESET_IN || usb_busreset || !usb_online || usb_suspend || !usb_highspeed;
    reg [1:0] cartio_release = 2'b00;
    always @(posedge pClk) begin
        if (cartio_block) cartio_release <= 2'b00;
        else if (!(&cartio_release))
            cartio_release <= {cartio_release[0], !usb_rxact && !usb_txact};
    end
    assign cartio_stream_reset = cartio_block || !(&cartio_release);

""")
# Scope replacements to FIFO/later bookkeeping only, keeping PHY reset unchanged.
i=u.index('    logic [12:0] cartio_txfifo_count;')
pre=u[:i]; f=u[i:]
assert f.count('.reset       (RESET_IN | usb_busreset)')==2
f=f.replace('.reset       (RESET_IN | usb_busreset)','.reset       (cartio_stream_reset)')
f=rep(f,'.wr_val_i    (cartio_tx_dval)', '.wr_val_i    (cartio_tx_dval && cartio_permit)')
f=rep(f,'.rd_commit_i (usb_txpktfin)', '.rd_commit_i (cartio_txcommit)')
f=rep(f,'.wr_commit_i (usb_rxpktval)', '.wr_commit_i (cartio_rxcommit)')
f=rep(f,'.wr_rewind_i (~usb_rxact)', '.wr_rewind_i (~cartio_rxact)')
f=rep(f,'assign cartio_rxfifo_rxrdy = (cartio_rxfifo_free', 'assign cartio_rxfifo_rxrdy = cartio_permit && (cartio_rxfifo_free')
f=span(f,'    // (command, arg) repeated;', 'endmodule\n\nmodule delay', """    // The diagnostic emits small replies; no short-packet FLUSH
    // accounting is needed. Advertise every committed byte and keep
    // the length stable while the controller owns the speculative read.
    // A retry rewinds the FIFO and the next idle cycle advertises it again.
    always @(posedge pClk) begin
        if (cartio_stream_reset) begin
            cartio_txcork <= 1'b1;
            cartio_txdat_len <= 12'd0;
        end else if (cartio_txact) begin
            cartio_txcork <= 1'b0;
        end else begin
            cartio_txcork <= cartio_txfifo_count == 13'd0;
            cartio_txdat_len <= (cartio_txfifo_count >= 13'd512) ? 12'd512 : cartio_txfifo_count[11:0];
        end
    end

""")
save('usbuvcuart_top.v',pre+f)
c=read(a.r67a/'cartio_top.v','627cc78b49cb3d9e54afa4dc807a53cfa6ec03e79c5d216bc23f1b9b0c25eead')
c=rep(c,'Pixsel Studios CHR-R67','Pixsel Studios CHR-R71')
c=rep(c,'8\'d9:  identity_byte = "6";','8\'d9:  identity_byte = "7";')
c=rep(c,'8\'d10: identity_byte = "7";','8\'d10: identity_byte = "1";')
save('cartio_top.v',c)
b=a.monitor.read_bytes()
assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()=='7e2ea7e73daff500b825db9cfd2bb762a777f99f'
m=b.decode()
m=rep(m,"DEBUG = 1'd0;","DEBUG = 1'd1;")
m=rep(m,"MINOR = 6'd14;","MINOR = 6'd7;")
m=rep(m,"MAJOR = 6'd18;","MAJOR = 6'd0;")
save('system_monitor.sv',m)
