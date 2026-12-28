#!/bin/sh
# Exact R17 native test plus the host-only dynamic callback adapter.
set -euf
cd "$(dirname "$0")"
ROOT="$(pwd)"
SRC="$ROOT/chr-r17/native/src"
BUILD="$ROOT/chr-r17/native/build"
python "$SRC/prepare_fixture.py" "$ROOT/chr-r16/fs"
COMMON="-std=c99 -Wall -Wextra -Werror -Wno-error=dangling-pointer -O1 -g"
gcc $COMMON -I"$BUILD/host-shim" -I"$BUILD/txt/include" -I"$BUILD" -I"$SRC" -fPIC -shared "$SRC/r17_catalogue.c" "$BUILD/txt/src/pff.c" "$ROOT/bridge.c" -o "$ROOT/libcatalogue.so"
gcc $COMMON -fsanitize=address,undefined -fno-pie -no-pie -I"$BUILD/host-shim" -I"$BUILD/txt/include" -I"$BUILD" -I"$SRC" "$SRC/r17_catalogue.c" "$SRC/r17_fixture_test.c" "$BUILD/txt/src/pff.c" -o "$ROOT/r17_fixture_test"
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 "$ROOT/r17_fixture_test"
nm -D "$ROOT/libcatalogue.so" | grep -E 'disk_|pf_|r17_|r26_'
