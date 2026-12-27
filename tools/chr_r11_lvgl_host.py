"""Derive host-only LVGL setup from exact successful CHR-R07 managed hash gate.
No target build, IDF source patch, firmware output, USB/BLE or hardware access.
"""
from pathlib import Path
from hashlib import sha256
import sys
src = Path(sys.argv[1]).read_bytes()
assert sha256(src).hexdigest() == "a17feb1d80d596754acb14f543acbbf01fa2acb996e9399a15f4287d40f793e9", "R07 exact source gate"
marker = 'profile="${CHR_R07_PROFILE:?Choose stock-size or ble-size}"'
text = src.decode()
assert text.count(marker)==1
preamble = text.split(marker)[0]
assert "component_gate() {" in preamble
# Reuses R07 setup only: no profile selection, transformation, or build.
run = r'''
export IDF_TARGET=esp32
idf.py reconfigure
lock_gate
component_gate
lv="$PWD/managed_components/lvgl__lvgl"
mapfile -t lvfiles < <(find "$lv/src" -name '*.c' | sort)
pic=/research/research/chr-r11/picture
ble=/research/research/chr-r11/bluetooth
test -r "$CHR_R11_SENDER_PACKET"
test -r "$CHR_R11_MAGENTA_PACKET"
sha256sum "$CHR_R11_SENDER_PACKET" "$CHR_R11_MAGENTA_PACKET" "$ble/chr_r11_image_rx.c" "$ble/chr_r11_image_rx.h" "$pic/lvgl_fixture.c"
cc --version | head -1
cc -std=c99 -O2 -DLV_CONF_SKIP -DLV_COLOR_DEPTH=16 -DLV_COLOR_16_SWAP=0 \
    '-DLV_COLOR_CHROMA_KEY=lv_color_hex(0xFF00FF)' -DLV_USE_ASSERT_STYLE=1 \
    -I"$lv" -I"$ble" "${lvfiles[@]}" "$ble/chr_r11_image_rx.c" "$pic/lvgl_fixture.c" -lm -o "$tmp/render_test"
timeout 30 "$tmp/render_test" "$CHR_R11_SENDER_PACKET" palette
timeout 30 "$tmp/render_test" "$CHR_R11_MAGENTA_PACKET" magenta
lock_gate
component_gate
test -z "$(git diff --name-only)"
echo CHR_R11_NO_TARGET_BUILD_NO_DEVICE_ACTION
'''
Path(sys.argv[2]).write_text(preamble+"\n"+run)
