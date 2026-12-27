#!/usr/bin/env bash
# Offline host-only reproduction. Inputs are directories of exact upstream
# source-text files. Do NOT supply device/media directories or firmware.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ $# == 2 ]] || { echo "Usage: $0 MAGIC_SOURCE_TREE SHINY_SOURCE_TREE"; exit 2; }
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
stage() {
    local src="$1" dst="$2" manifest="$3" sha path actual
    mkdir -p -- "$dst"
    while read -r sha path; do
        [[ -f "$src/$path" && ! -L "$src/$path" ]]
        actual="$(git hash-object "$src/$path")"
        [[ "$actual" == "$sha" ]] || { echo "SOURCE_MISMATCH $path"; exit 1; }
        mkdir -p -- "$dst/$(dirname "$path")"
        cp -- "$src/$path" "$dst/$path"
        [[ "$(git hash-object "$dst/$path")" == "$sha" ]]
        echo "SOURCE_BLOB $path $sha"
    done < "$manifest"
}
echo "MAGIC agentichunter-blip/magic-trick 1d687d20de6303ba2d55ad99300f57967600ab0d"
echo "CJSON Espressif ESP-IDF v5.3 cJSON submodule acc76239bee01d8e9c858ae2cab296704e52d916"
echo "SHINY twodayslate/shinyrelay f38b41dc689741e7a51eb4917077999e754c0600"
gcc --version | head -n1
node --version
python3 --version
stage "$1" "$scratch/magic" "$here/magic-beta17-blobs.txt"
stage "$2" "$scratch/shiny" "$here/shiny-x7-blobs.txt"
cd "$scratch/magic/mcu"
# Incomplete-type declarations for unused UI header pointers ONLY.
# No LVGL implementation or target UI behavior tested.
cat >tests/host/stubs/wifi/lvgl.h <<'SHIM'
#pragma once
typedef struct lv_obj_t lv_obj_t;
typedef struct lv_style_t lv_style_t;
SHIM
inc=(-I main -I components/common -I components/dlist -I components/button
     -I components/battery -I components/settings -I components/mutex -I components/osd
     -I components/osd/system -I components/osd/status -I components/menu_mgr
     -I components/tab -I tests/host/stubs/wifi -I tests/host/stubs -I ../cjson)
gcc -std=gnu11 -O2 -Wall -I main tests/host/wifi_file_store_test.c main/wifi_file_store.c -o ../wifi_file_store_test
../wifi_file_store_test
python3 tests/host/wifi_agent_test.py
node tests/host/wifi_page_test.js
gcc -std=gnu11 -O2 -ffunction-sections -fdata-sections "${inc[@]}" tests/host/wifi_network_test.c -Wl,--gc-sections -o ../wifi_network_test
../wifi_network_test
gcc -std=gnu11 -O2 -ffunction-sections -fdata-sections "${inc[@]}" tests/host/wifi_credentials_test.c -Wl,--gc-sections -o ../wifi_credentials_test
../wifi_credentials_test
gcc -std=gnu11 -O2 -ffunction-sections -fdata-sections "${inc[@]}" tests/host/wifi_http_test.c main/wifi_file_store.c ../cjson/cJSON.c main/sd_list.c main/wifi_credentials.c -Wl,--gc-sections -lm -o ../wifi_http_test
../wifi_http_test
echo "CHR_R12_MAGIC_WIFI_SIX_GROUPS_PASS"
cd "$scratch/shiny/mcu/components/nw/cartflash/host"
gcc -O2 -g -Wall -Wextra -std=gnu11 -I .. -I ../.. -o "$scratch/shiny/cf_install_test" cf_install_test.c ../cf_install.c
"$scratch/shiny/cf_install_test"
echo "CHR_R12_SHINY_CF_INSTALL_PASS"
