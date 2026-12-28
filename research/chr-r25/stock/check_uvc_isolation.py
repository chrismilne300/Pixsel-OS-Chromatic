#!/usr/bin/env python3
"""Offline exact-source predicate checks; not HDL simulation or hardware access."""
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1])
BASE = "esp32t/src/rtl/USB/USBUVCUART/"
PINS = {
    "esp32t/src/top.v": "fa60189ec47c85caad67815f07bdb326cfab59cf",
    BASE+"usbuvcuart_top.v": "a7873cda612cf8adaf297bca17f6b96366e85f1b",
    BASE+"uvc_control.v": "59fb7ceb8154962923ec9962089ce017d76c31c3",
    BASE+"usb_video/uvc_defs.v": "d94986bfa5066e2c1e911c054fa3065012f430d3",
}
def fetch(path, expected):
    data = (ROOT / path).read_bytes()
    actual = hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
    assert actual == expected, (path, actual, expected)
    print(f"PIN PASS {path} {actual}")
    return data.decode()

s = {p:fetch(p,h) for p,h in PINS.items()}
top, usb, uvc, defs = s.values()
def require(src, pattern):
    assert re.search(pattern, src, re.S), pattern

# Extract the actual reviewed constants, then test the index predicates.
uvc_base = int(re.search(r"`define UVC_INTERFACE_BASE\s+(\d+)", defs)[1])
require(defs, r"`define UVC_VS_INTERFACE\s+\(`UVC_INTERFACE_BASE \+ 1\)")
uart_base = int(re.search(r"`define UART_BASE_IFACE\s+8'd(\d+)", usb)[1])
require(usb, r"`define UART_CTRL_IFACE\s+\(`UART_BASE_IFACE\)")
uvc_index, uart_index = uvc_base+1, uart_base
require(uvc, r"wire selected = header_ready && index == `UVC_VS_INTERFACE && value\[7:0\] == 0")
require(usb, r"else if \(\(header_ready\) && \(wIndex == \{8'd0, `UART_CTRL_IFACE\}\)\) begin")
require(usb, r"if \(bmRequestType == 8'h21\).*?if \(\(bRequest == SET_CONTROL_LINE_STATE\) && \(wLength == 0\)\) begin\s+s_ctl_sig\[1:0\] <= wValue\[1:0\];")
require(usb, r"SET_CONTROL_LINE_STATE = 8'h22")
require(usb, r"ctrl_uart uart_if_ctrl\(.*?\.wIndex\(wIndex\).*?\.s_ctl_sig\(s_ctl_sig\)")
require(usb, r"uvc_control #\(.*?\.index\(wIndex\).*?\.scale_2x\(committed_scale_2x\)")
require(usb, r"uvc_capture capture \(.*?\.source_pixel\(video_pixel\).*?\.scale_2x\(committed_scale_2x\)")
require(usb, r"assign\s+E_UART_DTR = s_ctl_sig\[0\]")
require(usb, r"assign\s+E_UART_RTS = s_ctl_sig\[1\]")
require(top, r"ESP32_EN_INT <= ~UART_RTS;")
require(top, r"ESP32_IO0_INT <= \(DTRRTS == 2'b00\);")
# Distinct wIndex predicates proved exhaustively over the complete finite domain.
# This is not a cycle-accurate USB control parser or reset/transient test.
cases = 0
for header_ready in (False, True):
    for i in range(65536):
        selected_uvc_index = header_ready and i == uvc_index
        selected_uart_index = header_ready and i == uart_index
        assert not (selected_uvc_index and selected_uart_index)
        cases += 1
print(f"PASS index exclusivity {cases} (header_ready,wIndex) cases: UVC={uvc_index}, CDC={uart_index}")
# The non-reset synchronous control-line assignment is rejected for UVC wIndex.
# Positive control: exact CDC index, SET_CONTROL_LINE_STATE type/code/length allows change.
def line_state_write(i, t, r, n):
    return i == uart_index and t == 0x21 and r == 0x22 and n == 0
assert not line_state_write(uvc_index, 0x21, 0x22, 0)
assert line_state_write(uart_index, 0x21, 0x22, 0)
print("PASS negative UVC / positive CDC line-state write predicate")
print("LIMITS source predicates only; no HDL simulator, USB transactions, board operations, or installed binary equivalence")
