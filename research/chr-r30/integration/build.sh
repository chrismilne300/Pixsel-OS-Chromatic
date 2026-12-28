#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
cc=/tmp/r30-toolchain/gbdk/bin/lcc
R17=$PWD/r26-cat/chr-r17/native
mkdir -p obj
sed 's/PIXSEL OS   R19/PIXSEL OS   R30/' r19/catalogue_menu.c > catalogue_menu.c
inc=(-I. -Ir19 -Ir28-geo -Ir27-geo -I"$R17/src" -I"$R17/build/txt/include" -Ifixture)
"$cc" "${inc[@]}" -DR19_FIXTURE -c wrapper.c -o obj/ui.o
"$cc" "${inc[@]}" -c bridge.c -o obj/bridge.o
"$cc" "${inc[@]}" -c fetch.c -o obj/fetch.o
"$cc" "${inc[@]}" -c r27-geo/geometry.c -o obj/geometry.o
"$cc" "${inc[@]}" -c r28-geo/chain_guard.c -o obj/guard.o
"$cc" "${inc[@]}" -c "$R17/src/r17_catalogue.c" -o obj/catalogue.o
"$cc" "${inc[@]}" -c "$R17/build/txt/src/pff.c" -o obj/pff.o
"$cc" -Wm-yc -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-y -Wl-w -Wl-b_CODE=0x1200 -Wl-b_DATA=0xc200 -Wl-g_shadow_OAM=0xcc00 -o R30-FIXTURE-DO-NOT-INSTALL.gb obj/*.o
python seal.py
