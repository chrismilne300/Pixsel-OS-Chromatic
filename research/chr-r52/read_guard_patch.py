"""Source-only patch generator, no compiler, device, or FPGA image access.
Input is an exact public upstream top.v. Output is a review diff, not a bitstream.
"""
import argparse
import difflib
import hashlib
from pathlib import Path

PIN = "3092211dcf0b5b713b261d0a7634f26cf8c0918b"

def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

# Instead of modifying the USB command parser, clamp signals at its downstream
# mux. In this research image the normal emulation path never owns the bus.
REPLACE = (
("    cartridge_interface u_cartridge_interface (",
"""    // PIXSEL R52 candidate: fixed-map ROM acquisition only.
    wire diagnostic_rom_access = cartio_cart_enabled & cartridge_ready
        & cartio_cart_a_oe & ~cartio_cart_a[15];
    cartridge_interface u_cartridge_interface ("""),
(".cartridge_enable(cartio_enabled ? cartio_cart_enabled : ~(POWER_ON_FPGA | cartio_hclk_negedge))",
 ".cartridge_enable(cartio_cart_enabled)"),
(".core_a(cartio_enabled ? cartio_cart_a : core_cart_a)", ".core_a(cartio_cart_a)"),
(".core_clk(cartio_enabled ? cartio_cart_clk : core_cart_clk)", ".core_clk(diagnostic_rom_access ? cartio_cart_clk : 1'b1)"),
(".core_cs(cartio_enabled ? cartio_cart_cs : core_cart_cs)", ".core_cs(1'b1)"),
(".core_rd(cartio_enabled ? cartio_cart_rd : core_cart_rd)", ".core_rd(diagnostic_rom_access ? cartio_cart_rd : 1'b1)"),
(".core_wr(cartio_enabled ? cartio_cart_wr : core_cart_wr)", ".core_wr(1'b1)"),
(".core_d_out(cartio_enabled ? cartio_cart_d_out : core_cart_d_out)", ".core_d_out(8'b0)"),
(".core_data_dir_e(cartio_enabled ? cartio_cart_data_dir_e : core_cart_data_dir_e)", ".core_data_dir_e(1'b1)"),
(".core_a_oe(cartio_enabled ? cartio_cart_a_oe : 1'b1)", ".core_a_oe(diagnostic_rom_access)"),
(".core_rst(cartio_enabled ? cartio_cart_rst.value : 1'b0)", ".core_rst(1'b0)"),
(".core_rst_oe(cartio_enabled ? cartio_cart_rst.oe : 1'b0)", ".core_rst_oe(1'b0)"),
(".core_audio(cartio_enabled ? cartio_cart_audio.value : 1'b0)", ".core_audio(1'b0)"),
(".core_audio_oe(cartio_enabled ? cartio_cart_audio.oe : 1'b0)", ".core_audio_oe(1'b0)"),
("assign cartio_cart_d_in = core_cart_d_in;", "assign cartio_cart_d_in = diagnostic_rom_access ? core_cart_d_in : 8'b0;"),
("assign cartio_emu_lockout = cartio_enabled;", "assign cartio_emu_lockout = 1'b1;"),
)

def transform(raw):
    if git_blob(raw) != PIN:
        raise ValueError("wrong upstream top.v blob")
    source = raw.decode("utf-8")
    for old, new in REPLACE:
        if source.count(old) != 1:
            raise ValueError("ambiguous patch anchor")
        source = source.replace(old, new, 1)
    return source

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("top",type=Path)
    a=p.parse_args()
    raw=a.top.read_bytes()
    updated=transform(raw)
    print("".join(difflib.unified_diff(raw.decode().splitlines(True),updated.splitlines(True),
               "a/esp32t/src/top.v","b/esp32t/src/top.v")),end="")
if __name__ == "__main__": main()
