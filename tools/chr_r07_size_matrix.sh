#!/usr/bin/env bash
# Disposable hosted container only: no attached hardware, no flash or deployment.
set -euo pipefail
: "${IDF_PATH:?}"
test "$(git -C "$IDF_PATH" rev-parse HEAD)" = e0991facf5ecb362af6aac1fae972139eb38d2e4
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
# Upstream historical candidate, not claimed to be ModRetro's exact manager version.
# ESP-IDF's core Python requirements remain enforced. The original SDK constraint
# file is recorded; its package-version constraint is intentionally not used
# for this isolated compatibility experiment. Record before/after and pip check.
echo "BASE_PYTHON_ENV"
python -m pip freeze
python -m pip download --no-deps --only-binary=:all: -d "$tmp" idf-component-manager==2.0.0
wheel="$tmp/idf_component_manager-2.0.0-py3-none-any.whl"
echo "d35e77e44533e7814d7d23645c61107c00810c4ff94ce6edefb5b657f84654d6  $wheel" | sha256sum -c -
python -m pip install --only-binary=:all: "$wheel" 'pydantic==2.9.2' 'pydantic-settings==2.5.2' 'jsonref==1.1.0'
python -m pip check
echo "CANDIDATE_PYTHON_ENV"
python -m pip freeze
export IDF_PYTHON_CHECK_CONSTRAINTS=no
echo "CHR_R07_EXPLICIT_CANDIDATE: SDK constraints check disabled in disposable container only; pip check passed"
python - <<'PY'
from importlib.metadata import version
from idf_component_tools.lock.manager import FORMAT_VERSION
assert version("idf-component-manager") == "2.0.0"
assert FORMAT_VERSION == "2.0.0"
print("COMPONENT_MANAGER="+version("idf-component-manager")+" LOCK_FORMAT="+FORMAT_VERSION)
PY
idf.py --version
git -C "$IDF_PATH" submodule status --recursive
git clone --no-checkout https://github.com/ModRetro/oss-chromatic-console-mcu.git "$tmp/project"
git -C "$tmp/project" checkout --detach 63ed3b62b16768ad2415c9e3b865b438ca40fcc6
cd "$tmp/project"
test "$(git rev-parse HEAD)" = 63ed3b62b16768ad2415c9e3b865b438ca40fcc6
test -z "$(git status --porcelain --untracked-files=no)"
echo "STOCK_MCU_COMMIT=$(git rev-parse HEAD)"
echo "f82d0aa8d5404d1cd3042cb569bdaf8a6e3638cf7e23951252bdd8b0f7ef2f08  dependencies.lock" | sha256sum -c -
cp dependencies.lock "$tmp/original.lock"
lock_gate() {
  echo "ORIGINAL_LOCK_SHA=$(sha256sum "$tmp/original.lock" | cut -d' ' -f1)"
  echo "CURRENT_LOCK_SHA=$(sha256sum dependencies.lock | cut -d' ' -f1)"
  if ! cmp -s "$tmp/original.lock" dependencies.lock; then
    diff -u "$tmp/original.lock" dependencies.lock || true
    echo "STRICT_LOCK_FAIL"
    return 1
  fi
  echo "STRICT_LOCK_PASS"
}
component_gate() {
  python - <<'PY'
from idf_component_tools.hash_tools.validate_managed_component import validate_managed_component_by_hashdir, validate_managed_component_by_hashfile
root="managed_components/lvgl__lvgl"
expected="d7c1ac037ae6e85d94897f807d6e7ba0946a83e720074fc95a4f6241da9f9f53"
assert validate_managed_component_by_hashfile(root, expected), "component hash marker mismatch"
assert validate_managed_component_by_hashdir(root, expected), "component contents mismatch"
print("LVGL_CONTENT_HASH_PASS="+expected)
PY
}

profile="${CHR_R07_PROFILE:?Choose stock-size or ble-size}"
case "$profile" in
  stock-size|ble-size) ;;
  *) echo "Unknown profile"; exit 1 ;;
esac
if test "$profile" = ble-size; then
# Copy only our research code into a disposable tree; upstream stock files
# remain unchanged except the appended configuration below.
mkdir components/chr_r05_hid
echo 'b30d578d69cf04f44f56c320849ce031d9327e7f039a5bbd4b18c3af0a51e54e  /research/research/chr_r04_pad/pad.c' | sha256sum -c -
echo 'fdb3775a0913e7200e8da6e7315fee716859c0a6c2dc28b6dd15a5bbf7b414b1  /research/research/chr_r04_pad/pad.h' | sha256sum -c -
cp /research/research/chr_r04_pad/pad.{c,h} components/chr_r05_hid/
cp /research/research/chr_r05_hid/{CMakeLists.txt,esp_adapter.c,tx_policy.c,tx_policy.h} components/chr_r05_hid/
cat >> sdkconfig.defaults <<'CFG'

# CHR-R05 link-only peripheral profile, NOT a deployable firmware.
CONFIG_BT_ENABLED=y
CONFIG_BT_NIMBLE_ENABLED=y
CONFIG_BTDM_CTRL_MODE_BLE_ONLY=y
CONFIG_BT_NIMBLE_HID_SERVICE=y
CONFIG_BT_NIMBLE_ROLE_PERIPHERAL=y
CONFIG_BT_NIMBLE_ROLE_BROADCASTER=y
CONFIG_BT_NIMBLE_MAX_CONNECTIONS=1
CONFIG_BT_NIMBLE_MAX_BONDS=1
CONFIG_BT_NIMBLE_SECURITY_ENABLE=y
CFG
cat >> sdkconfig.defaults <<'CFG'
# R05B: outbound peripheral only, retain security and error logging.
CONFIG_BT_NIMBLE_ROLE_CENTRAL=n
CONFIG_BT_NIMBLE_ROLE_OBSERVER=n
CONFIG_BT_NIMBLE_SVC_HID_MAX_INSTANCES=1
CONFIG_BT_NIMBLE_SVC_HID_MAX_RPTS=1
CONFIG_BT_NIMBLE_LOG_LEVEL_ERROR=y
CONFIG_BT_NIMBLE_SM_LEGACY=y
CONFIG_BT_NIMBLE_SM_SC=y
CFG
fi
if test "$profile" != stock-debug; then
  cat >> sdkconfig.defaults <<'CFG'

# CHR-R06: compiler size profile only. Preserve stock assertions and recovery.
CONFIG_COMPILER_OPTIMIZATION_SIZE=y
CFG
fi
echo "CHR_R07_PROFILE=$profile"
export IDF_TARGET=esp32
idf.py reconfigure
lock_gate
component_gate
# Transform only after the exact managed dependency has been verified.
python /research/tools/chr_r07_generate.py "$PWD" "$tmp/host-fixtures"
if test "$profile" = stock-size; then
  cc -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined -g \
    /research/research/chr_r07_rle/{rle,test_rle}.c -o "$tmp/rle_test"
  ASAN_OPTIONS=detect_leaks=0 "$tmp/rle_test"
  lv="$PWD/managed_components/lvgl__lvgl"
  mapfile -t lvfiles < <(find "$lv/src" -name '*.c' | sort)
  cc -std=c99 -O2 -DLV_CONF_SKIP -DLV_COLOR_DEPTH=16 -DLV_COLOR_16_SWAP=0 \
    '-DLV_COLOR_CHROMA_KEY=lv_color_hex(0xFF00FF)' -DLV_USE_ASSERT_STYLE=1 \
    -I"$lv" -I/research/research/chr_r07_rle \
    "${lvfiles[@]}" /research/research/chr_r07_rle/{rle,adapter,test_lvgl}.c \
    "$tmp"/host-fixtures/*.c -lm -o "$tmp/render_test"
  timeout 30 "$tmp/render_test"
fi
cp /research/research/chr_r07_rle/{rle.c,rle.h,adapter.c,adapter.h} components/images/
python - <<'PYEDIT'
from pathlib import Path
p=Path("components/images/CMakeLists.txt")
s=p.read_text();assert s.count('    REQUIRES lvgl')==1
p.write_text(s.replace('    REQUIRES lvgl','    "rle.c"\n    "adapter.c"\n    REQUIRES lvgl'))
p=Path("main/main.c");s=p.read_text();assert s.count('    lv_init();')==1
s=s.replace('    lv_init();','    lv_init();\n    extern bool chr_r07_register_decoder(void);\n    ESP_ERROR_CHECK(chr_r07_register_decoder() ? ESP_OK : ESP_ERR_NO_MEM);')
p.write_text(s)
PYEDIT
idf.py reconfigure
grep -Fx CONFIG_COMPILER_OPTIMIZATION_ASSERTIONS_ENABLE=y sdkconfig
if test "$profile" = stock-debug; then
  grep -Fx CONFIG_COMPILER_OPTIMIZATION_DEBUG=y sdkconfig
  grep -Fx '# CONFIG_BT_ENABLED is not set' sdkconfig
else
  grep -Fx CONFIG_COMPILER_OPTIMIZATION_SIZE=y sdkconfig
fi
if test "$profile" = ble-size; then
  for cfg in CONFIG_BT_ENABLED=y CONFIG_BT_NIMBLE_ENABLED=y CONFIG_BTDM_CTRL_MODE_BLE_ONLY=y CONFIG_BT_NIMBLE_HID_SERVICE=y CONFIG_BT_NIMBLE_ROLE_PERIPHERAL=y CONFIG_BT_NIMBLE_MAX_CONNECTIONS=1 CONFIG_BT_NIMBLE_MAX_BONDS=1 CONFIG_BT_NIMBLE_SECURITY_ENABLE=y '# CONFIG_BT_NIMBLE_ROLE_CENTRAL is not set' '# CONFIG_BT_NIMBLE_ROLE_OBSERVER is not set' CONFIG_BT_NIMBLE_SVC_HID_MAX_INSTANCES=1 CONFIG_BT_NIMBLE_SVC_HID_MAX_RPTS=1 CONFIG_BT_NIMBLE_LOG_LEVEL_ERROR=y CONFIG_BT_NIMBLE_SM_LEGACY=y CONFIG_BT_NIMBLE_SM_SC=y CONFIG_BT_NIMBLE_ROLE_BROADCASTER=y; do
    grep -Fx "$cfg" sdkconfig
  done
else
  grep -Fx '# CONFIG_BT_ENABLED is not set' sdkconfig
fi
python - "$profile" <<'PYFLAGS'
import json,shlex,sys
profile=sys.argv[1]
cmds=json.load(open("build/compile_commands.json"))
expected="-Og" if profile=="stock-debug" else "-Os"
for file in ["/main/main.c","/components/button/button.c","/managed_components/lvgl__lvgl/src/core/lv_obj.c"] + (["/components/chr_r05_hid/esp_adapter.c"] if profile=="ble-size" else []):
    rows=[r for r in cmds if r["file"].endswith(file)]
    assert len(rows)==1,(file,len(rows))
    row=rows[0]
    words=row.get("arguments") or shlex.split(row["command"])
    opt=[x for x in words if x in ("-Og","-Os","-O0","-O1","-O2","-O3","-Ofast","-Oz")]
    print("COMPILE_FLAGS",file,opt)
    assert opt and opt[-1]==expected,(file,opt)
PYFLAGS
set +e
idf.py build
status=$?
set -e
echo "BUILD_EXIT=$status"
lock_gate
component_gate
# Exact source changes limited to six backgrounds + image CMake + main registration + size profile.
python - <<'PYDIFF'
import subprocess
expected={"sdkconfig.defaults","main/main.c","components/images/CMakeLists.txt"}|{"components/images/"+n+".c" for n in ("menu_controls","menu_display","menu_palette","menu_palette_gbc","menu_status","menu_system")}
actual=set(subprocess.check_output(["git","diff","--name-only"],text=True).splitlines())
assert actual==expected,(actual,expected)
print("R07_TRACKED_DIFF_GATE_PASS",sorted(actual))
PYDIFF
git diff -- sdkconfig.defaults
echo '7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820  build/partition_table/partition-table.bin' | sha256sum -c -
if test -f build/mcu_fw.elf; then
  xtensa-esp32-elf-nm build/mcu_fw.elf > "$tmp/symbols"
  if test "$profile" = ble-size; then
  for symbol in chr_r05_link_probe esp_hidd_dev_input_set esp_hidd_dev_init nimble_port_init nimble_port_deinit chr_tx_tick; do
    grep -E " [Tt] $symbol$" "$tmp/symbols"
  done
  # Verify the link root has no direct callers in the complete disassembly.
  xtensa-esp32-elf-objdump -d build/mcu_fw.elf > "$tmp/disassembly"
  if grep -E 'call[048x]+.*<chr_r05_link_probe>' "$tmp/disassembly"; then
    echo "UNEXPECTED_DIRECT_CALL"; exit 1
  fi
  echo "LINK_ROOT_PRESENT_NO_DIRECT_CALL_FOUND"
  else
    if grep -E " [Tt] chr_r05_link_probe$" "$tmp/symbols"; then
      echo "UNEXPECTED_HID_LINK_ROOT"; exit 1
    fi
  fi
  xtensa-esp32-elf-size -A build/mcu_fw.elf
  echo "COMPONENT_SIZE_BREAKDOWN"
  python -m esp_idf_size --archives build/mcu_fw.map
  python /research/tools/chr_r07_link_verify.py build/mcu_fw.elf /research/evidence/CHR-R06_CI_EXCERPTS.txt
fi
if test -f build/mcu_fw.bin; then
  bytes=$(stat -c %s build/mcu_fw.bin)
  baseline=729520; test "$profile" != ble-size || baseline=1037136
  echo "APP_BYTES=$bytes R06_MATCHED_BYTES=$baseline SAVED_BYTES=$((baseline-bytes)) FACTORY_BYTES=1048576 REMAINING_BYTES=$((1048576-bytes))"
  sha256sum build/mcu_fw.bin
fi
if test "$status" -eq 0; then
  idf.py size
  echo "CHR_R07_LINK_BUILD_PASS"
fi
exit "$status"
