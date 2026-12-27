#!/usr/bin/env bash
# Host build only; run on a disconnected development system or hosted CI.
# No device discovery, serial access, monitor, programmer, flash, or deploy action.
set -euo pipefail
mode="${1:-}"
case "$mode" in stock|hid-device|hid-host) ;; *) echo "usage: $0 stock|hid-device|hid-host" >&2; exit 2;; esac
: "${IDF_PATH:?ESP-IDF v5.3 environment must already be activated}"
pin=e0991facf5ecb362af6aac1fae972139eb38d2e4
mcu=63ed3b62b16768ad2415c9e3b865b438ca40fcc6
actual="$(git -C "$IDF_PATH" rev-parse HEAD)"
[[ "$actual" == "$pin" ]] || { echo "ESP-IDF revision mismatch: $actual" >&2; exit 1; }
idf.py --version
git -C "$IDF_PATH" submodule status --recursive
# Each invocation uses its own throwaway source/build tree.
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
if [[ "$mode" == stock ]]; then
    git clone --no-checkout https://github.com/ModRetro/oss-chromatic-console-mcu.git "$tmp/project"
    git -C "$tmp/project" checkout --detach "$mcu"
    test "$(git -C "$tmp/project" rev-parse HEAD)" = "$mcu"
    test -z "$(git -C "$tmp/project" status --porcelain --untracked-files=no)"
    echo "STOCK_MCU_COMMIT=$mcu"
    before="$(sha256sum "$tmp/project/dependencies.lock" | cut -d' ' -f1)"
else
    sample="esp_hid_device"
    [[ "$mode" == hid-host ]] && sample="esp_hid_host"
    cp -a "$IDF_PATH/examples/bluetooth/$sample" "$tmp/project"
    echo "STOCK_SAMPLE=$sample"
    sha256sum "$tmp/project/sdkconfig.defaults"
fi
cd "$tmp/project"
# Build commands only. no port parameter and no physical device access.
idf.py set-target esp32
idf.py build
idf.py size
if [[ "$mode" == stock ]]; then
    after="$(sha256sum dependencies.lock | cut -d' ' -f1)"
    echo "DEPENDENCIES_LOCK_BEFORE=$before"
    echo "DEPENDENCIES_LOCK_AFTER=$after"
    # A different lockfile means this is not an exact dependency build.
    test "$before" = "$after"
    git diff --exit-code -- .
fi
echo "BUILD_BINARY_HASHES (temporary artifacts only)"
find build -maxdepth 2 -type f \( -name '*.bin' -o -name '*.elf' -o -name '*.map' \) -print0 | sort -z | xargs -0 -r sha256sum
echo "BUILD_ONLY_PASS mode=$mode idf=$actual"
