#!/bin/bash
set -euo pipefail
# Args: unchanged R16 fs root, unchanged R17 native/src, prior R19 paired-provider work root.
r16=$(realpath "$1")
r17=$(realpath "$2")
r19=$(realpath "$3")
here=$(dirname "$(realpath "$0")")
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
cd "$temp"
# Refuse drift from the recovered source set; R16 preparation independently pins R02, R06 and Petit FatFs.
sha256sum --check <<PINS
f88ed16ab92bd842266c6872c72c275ebcc645d46150f2f50f67c2444a81891a  $r16/r16_catalogue.py
fc6fc795f42d1ba4bbadf808baa5ab7ccab3cef90ae5dd3c63f55aba122b4f80  $r19/r19_provider.c
28a89ae016146cc24a4741de77c2097c48100f581a82928de18fda33c3ec57ce  $r19/r19_provider.h
1a1f63930e36431af08529c47d30838031800efd227bd26e4735b8d7b5186dfa  $r19/prepare.py
4e070542aeed760d08fd1dd8664acc069674388f1fb790774ed0a466c032d849  $r17/r17_catalogue.c
78605585de6ba1b9de68db6d3004d542eefbd60bd49cee62882fe0fae9c80dc0  $r17/r17_catalogue.h
PINS
python3 "$r19/prepare.py" "$r16"
gcc -std=c99 -g -O1 -Wall -Wextra -Werror -fPIC -shared -fsanitize=undefined -DR19_OFFLINE_TEST -Ishim -Ipff/include -I"$r17" -I"$r19" "$r19/r19_provider.c" "$r17/r17_catalogue.c" pff/src/pff.c -o model.so
! nm model.so | grep -E '\b(disk_writep|pf_write)$'
printf "PASS: shared fixture object exports no disk_writep or pf_write.\n"
UBSAN_OPTIONS=halt_on_error=1 python3 "$here/test_frame_bridge.py" "$r16" "$PWD/model.so"
