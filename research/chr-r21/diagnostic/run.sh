#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
GBDK="$(realpath "${1:?GBDK 4.4.0 directory}")"
SAMEBOY="$(realpath "${2:?SameBoy shared library}")"
menu="$(realpath "${3:?R19 menu directory}")"
native="$(realpath "${4:?R17 native build directory}")"
provider="$(realpath "${5:?R19 paired provider directory}")"
r16="$(realpath "${6:?R16 fs directory}")"
r20="$(realpath "${7:?R20 native directory}")"
trap 'rm -f linked.gb test_gate test_native_generated.py' EXIT
sha256sum -c <<PINS
1f107c11655d2376ba6b55fae4ec74fb48352c095d0d0cdcf4a525a0015f4298  $GBDK/bin/lcc
0f27d42e5294022736b95fd3818f70bbac314245fe008e5fa879f866739785b6  $SAMEBOY
a42a1ac5efe21dc72756af0aef55f2ada2bc50db7d430f18b6eac3b2dd99a0b7  $menu/catalogue_menu.c
cadb0726740e18f69ec1897ac8bb6b4cfd43ee0e8ad8b0e6118cf1d7146dac04  $menu/native_assets.h
7871fc0a132e2c7a9748297c064f78effb599784e387617790b31e0a88adb607  $menu/paired/paired_transport.c
4e070542aeed760d08fd1dd8664acc069674388f1fb790774ed0a466c032d849  $native/src/r17_catalogue.c
78605585de6ba1b9de68db6d3004d542eefbd60bd49cee62882fe0fae9c80dc0  $native/src/r17_catalogue.h
b091dfd30cc123013514cad6cfed9bb9eb22e32e532da5818f1752a55629a1e5  $native/build/txt/src/pff.c
eabbf9198c2e69c745b8a37d002cf4529c918e38efc5bbcf3e91ae5a2e83b61f  $native/build/r17_fixture.h
fc6fc795f42d1ba4bbadf808baa5ab7ccab3cef90ae5dd3c63f55aba122b4f80  $provider/r19_provider.c
28a89ae016146cc24a4741de77c2097c48100f581a82928de18fda33c3ec57ce  $provider/r19_provider.h
f88ed16ab92bd842266c6872c72c275ebcc645d46150f2f50f67c2444a81891a  $r16/r16_catalogue.py
ab7fb96e80a48c629c03ff2f0409e49b9427c77a36c1b82324aee1229dac91de  $r20/test_overlay.py
83554970028151f3fd6826f95051b0a796bd36d104a0325c1eec20f90490e32e  $r20/overlay_fixture.py
PINS
python prepare_reference.py "$r16" | tee reference_receipt.txt
gcc -std=c99 -O1 -g -Wall -Wextra -Wno-unknown-pragmas -DR19_OFFLINE_TEST -fsanitize=address,undefined -fno-pie -no-pie -I"$provider" -I"$native/src" -I"$native/build" -I"$native/build/host-shim" -I"$native/build/txt/include" r21_gate.c test_gate.c "$menu/paired/paired_transport.c" "$provider/r19_provider.c" "$native/src/r17_catalogue.c" "$native/build/txt/src/pff.c" -o test_gate
if nm test_gate | grep -E '\b(disk_writep|pf_write)$';then exit 1;fi
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./test_gate | tee host_receipt.txt
"$GBDK/bin/lcc" -DR19_FIXTURE -DR19_OFFLINE_TEST -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-b_CODE=0x0940 -Wl-m -Wl-j -I"$menu" -I"$native/src" -I"$native/build/txt/include" -I"$native/build" -I"$provider" -o linked.gb r21_menu.c r21_gate.c "$menu/paired/paired_transport.c" "$provider/r19_provider.c" "$native/src/r17_catalogue.c" "$native/build/txt/src/pff.c" > build.log 2>&1
if grep -Eq 'DEF (_disk_writep|_pf_write|_pf_read|_pf_lseek) ' linked.noi; then exit 1;fi
python adapt_harness.py "$r20"
python test_native_generated.py "$SAMEBOY" | tee native_receipt.txt
python make_atlas.py
sha256sum r21_gate.{c,h} r21_menu.c r21_reference.h prepare_reference.py adapt_harness.py test_gate.c make_atlas.py run.sh host_receipt.txt reference_receipt.txt native_receipt.txt evidence/gate-native-receipt.json evidence/R21-sameboy-atlas.png > artifact-sha256.txt
