#!/bin/sh
set -eu
cd "$(dirname "$0")"
G="$1/bin/lcc"; B="../r26-cat/chr-r17/native"
I="-I$B/src -I$B/build/txt/include -I../r27-geometry -Ibuild"
mkdir -p build temp
export TMPDIR="$PWD/temp"
"$G" $I -c "$B/src/r17_catalogue.c" -o build/catalogue.o
"$G" $I -c "$B/build/txt/src/pff.c" -o build/pff.o
"$G" $I -c ../r27-geometry/geometry.c -o build/geometry.o
"$G" $I -c chain_guard.c -o build/chain_guard.o
"$G" $I -DR27_DIRECT_FIXTURE -c native_bridge.c -o build/bridge.o
"$G" $I -c native_test.c -o build/test.o
"$G" -Wl-m -Wl-y -Wl-w -Wl-b_CODE=0x1200 -Wl-b_DATA=0xc100 -o build/direct.gb build/bridge.o build/test.o build/catalogue.o build/pff.o build/geometry.o build/chain_guard.o
"$G" $I -c native_bridge.c -o build/overlay_bridge.o
"$G" $I -c ../r27-transport/fetch.c -o build/fetch.o
"$G" -Wl-m -Wl-y -Wl-w -Wl-b_CODE=0x1200 -Wl-b_DATA=0xc100 -o build/overlay.gb build/overlay_bridge.o build/test.o build/catalogue.o build/pff.o build/geometry.o build/chain_guard.o build/fetch.o
