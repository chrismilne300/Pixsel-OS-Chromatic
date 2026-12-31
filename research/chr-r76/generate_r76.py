#!/usr/bin/env python3
"""Exact R07 -> R76 narrow source-hardening delta; no hardware or compiler."""
import argparse,hashlib
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('r07',type=Path);p.add_argument('stock_cart',type=Path)
p.add_argument('process_config',type=Path);p.add_argument('out',type=Path)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
def read(p,sha):
 b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()==sha,p;return b.decode()
def rep(s,x,y):
 assert s.count(x)==1,(x,s.count(x));return s.replace(x,y,1)
def save(name,s): (a.out/name).write_bytes(s.encode())
t=read(a.r07/'top.v','f8ac0f17663f1c212c90bfb6174e8b03a7820b687f21318db6fa075afb263460')
t=rep(t,'    // CartIO: inout because SET_ADDR_AS_INPUTS\n    inout   [15:0]      CART_A,','    // Stock direction: address output, fixed idle value in this diagnostic.\n    output  [15:0]      CART_A,')
t=rep(t,'    // Cartio: inout because some flash cartridges need this held high to enable flash chip commands\n    inout               CART_AUDIN,','    // Stock input-only audio pin: no diagnostic output driver.\n    input               CART_AUDIN,')
t=rep(t,"    output reg          ESP32_EN = 1'b0,","    output              ESP32_EN,")
t=rep(t,"    wire PHY_CLKOUT;\n    reg [1:0] esp_boot_release", "    wire PHY_CLKOUT;\n    reg esp32_en_state = 1'b0;\n    assign ESP32_EN = esp32_en_state;\n    reg [1:0] esp_boot_release")
assert t.count("ESP32_EN <=")==3
t=t.replace("ESP32_EN <=", "esp32_en_state <=")

t=rep(t,'''    // CHR-R67: hard isolation. No owner, no power, no outward drive requests.
    // Preserve the original idle levels for both board straps via the existing
    // cartridge_interface with every core control constant. Power/OE are tied
    // independently at the top-level rather than relying on the state machine.''',
'''    // CHR-R76: use the pinned stock cartridge_interface and stock pad
    // directions, including input-only CART_AUDIN. Core inputs are fixed to
    // inactive values, and power/OE are hard OFF at the top-level.''')
t=rep(t,'''        .CART_CTRL_OE(),
        .CART_PWR_EN(),
        .core_a_oe(1'b0),
        .core_rst(1'b0),
        .core_rst_oe(1'b0),
        .core_audio(1'b0),
        .core_audio_oe(1'b0),
        .CART_AUDIO(CART_AUDIN)''','''        .CART_CTRL_OE(),
        .CART_PWR_EN()''')
save('top.v',t)
b=a.stock_cart.read_bytes()
assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()=='3c57ff59b16706f2a5bf4474582ebc7b3d554170'
(a.out/'cartridge_interface.v').write_bytes(b)
u=read(a.r07/'usbuvcuart_top.v','a3bca5ed8ea65946e0db3d574942658cdcf93e8a4e1806c797f111fb780a66c6')
u=rep(u,'    output              cartio_stream_reset,','    output              cartio_stream_reset /* synthesis syn_keep=1 */,')
u=rep(u,'    wire usb_busreset;','    wire usb_busreset /* synthesis syn_keep=1 */;')
u=rep(u,'    wire PHY_RESET;','    wire PHY_RESET /* synthesis syn_keep=1 */;')
u=rep(u,'    wire        RESET_IN;','    wire        RESET_IN /* synthesis syn_keep=1 */;')
u=rep(u,'    wire cartio_permit = !cartio_stream_reset;','''    wire cartio_permit /* synthesis syn_keep=1 */;
    assign cartio_permit = !cartio_stream_reset;''')
u=rep(u,'''    // The PHY/controller IP reports online/suspend/bus-reset in pClk.
    // Await two consecutive idle cycles after any block. Immediate gate
    // closure plus shared synchronous state clear: no half-command survives.
    wire cartio_block = RESET_IN || usb_busreset || !usb_online || usb_suspend || !usb_highspeed;
    reg [1:0] cartio_release = 2'b00;
    always @(posedge pClk) begin''','''    // CHR-R76: include both reset requests explicitly. Preserve the
    // shared inhibit/permit nets across encrypted IP boundaries; check the
    // actual Gowin netlist instead of assuming the keep attribute succeeds.
    // Async latch of a block holds the parser/FIFO reset through a stopped
    // or missed clock; two consecutive idle pClk edges are needed to reopen.
    wire cartio_block /* synthesis syn_keep=1 */;
    assign cartio_block = RESET_IN || PHY_RESET || usb_busreset ||
                          !usb_online || usb_suspend || !usb_highspeed;
    reg [1:0] cartio_release = 2'b00;
    always @(posedge pClk or posedge cartio_block) begin''')
u=rep(u,"16'h0271","16'h0276")
u=rep(u,'"PIXSEL R71 ID (DEBUG)"','"PIXSEL R76 ID (DEBUG)"')
save('usbuvcuart_top.v',u)
c=read(a.r07/'cartio_top.v','240da86bacb1b26ef71b033b6da486bc25da8473fb7113321099b6e61db93208')
c=rep(c,'Pixsel Studios CHR-R71','Pixsel Studios CHR-R76')
c=rep(c,'8\'d10: identity_byte = "1";','8\'d10: identity_byte = "6";')
save('cartio_top.v',c)
m=read(a.r07/'system_monitor.sv','5eaf4917294cdaa560af7e984ae226c21f300c0553a22a4d2a49eb884a787685')
m=rep(m,"MINOR = 6'd7;","MINOR = 6'd8;");save('system_monitor.sv',m)
cfg=read(a.process_config,'5fa33fabe888d640fc64a073d006661e8476791148914148fab9cbf28c127406')
cfg=rep(cfg,'"USERCODE": "1337D00D"','"USERCODE": "50585276"')
save('evt1_x2_process_config.json',cfg)
