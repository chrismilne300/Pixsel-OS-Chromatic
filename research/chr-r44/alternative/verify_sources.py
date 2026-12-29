"""Verify source-only audit input blobs; does not download or modify files."""
import argparse
import hashlib
import json
from pathlib import Path

PINS = {
    "mcu/README.md": "a785e58f710e48fa6153fbbea43695fc15d26bbf",
    "mcu/main/board.h":"7eaf69da5c4d5f8eb1e7de840709db0e226d5475",
    "mcu/main/fpga_rx.c":"429026fc2dd709b00ade2a3d61128fe4709b753a",
    "fpga/esp32t/src/top.v":"fa60189ec47c85caad67815f07bdb326cfab59cf",
    "fpga/esp32t/src/rtl/EMU/cartridge_interface.v":"3c57ff59b16706f2a5bf4474582ebc7b3d554170",
    "fpga/esp32t/src/rtl/BSP/mem_system_top.sv":"5e07538f491c549638dd1438741bc88dc330cd16",
    "fpga/esp32t/src/rtl/USB/USBUVCUART/usb_video/uvc_defs.v":"d94986bfa5066e2c1e911c054fa3065012f430d3",
    "fpga/esp32t/src/rtl/USB/USBUVCUART/usb_video/usb_descriptor_video.v":"3f6f2a0193107c2b238cb8b8438f8ae1764218e5",
    "fpga/esp32t/src/rtl/USB/USBUVCUART/uvc_control.v":"59fb7ceb8154962923ec9962089ce017d76c31c3",
    "fpga/esp32t/src/rtl/USB/USBUVCUART/uvc_capture.v":"aa746b08a459b455326bf07b4f5bc4cdfaa86392",
    "fpga/esp32t/src/rtl/USB/USBUVCUART/usbuvcuart_top.v":"a7873cda612cf8adaf297bca17f6b96366e85f1b",
}
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('source_root',type=Path)
    a=arg.parse_args()
    files=[]
    for path, expected in PINS.items():
        raw=(a.source_root/path).read_bytes()
        actual=blob(raw)
        files.append(dict(path=path,expected_git_blob=expected,actual_git_blob=actual,sha256=hashlib.sha256(raw).hexdigest(),match=actual==expected))
    print(json.dumps(dict(all_match=all(f['match'] for f in files),files=files),indent=2))
    raise SystemExit(0 if all(f['match'] for f in files) else 1)
