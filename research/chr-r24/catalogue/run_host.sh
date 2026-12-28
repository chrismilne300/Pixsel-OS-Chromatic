#!/usr/bin/env bash
set -euo pipefail
test "$#" -eq 2 || { echo "usage: run_host.sh /path/to/pinned-R16-fs /path/to/R17-native" >&2; exit 2; }
R16=$(realpath "$1")
R17=$(realpath "$2")
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/native/src"
# Freeze original exact baseline blobs; source copies only.
for f in r17_catalogue.c r17_catalogue.h r17_fixture_test.c prepare_fixture.py; do
 cp "$R17/src/$f" "$WORK/native/src/$f"
done
python - "$WORK/native/src" <<'PY'
import hashlib,sys,pathlib
d=pathlib.Path(sys.argv[1])
for name,expected in {
 "r17_catalogue.c":"d5d5a302b36661118cbefe8c5a4b053fae85d0ae",
 "r17_catalogue.h":"8d55e14418ca3bfdfbcc5c1b1fc868c4ed95782c",
 "r17_fixture_test.c":"60384e4a74e93b49b5c1b7a6fbcf82516d72388e",
 "prepare_fixture.py":"b0818752c834a55807d96e987aa5d3ae15d2abf3",
}.items():
 b=(d/name).read_bytes()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==expected,name
 print("PIN_R17",name,expected)
PY
python "$WORK/native/src/prepare_fixture.py" "$R16"
python "$HERE/prepare_collision.py" "$R16" "$WORK/native/build"
gcc -std=c99 -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined -fno-pie -no-pie \
 -I"$WORK/native/build/host-shim" -I"$WORK/native/build/txt/include" \
 -I"$WORK/native/build" -I"$WORK/native/src" -I"$HERE" \
 "$WORK/native/src/r17_catalogue.c" "$HERE/test_catalogue.c" \
 "$HERE/r24_titles.c" "$WORK/native/build/txt/src/pff.c" -o "$WORK/testcat"
if nm "$WORK/testcat" | grep -E ' (pf_write|disk_writep|pf_read|pf_lseek)$'; then exit 1; fi
echo "NO PFF WRITE OR FILE PAYLOAD READ SYMBOLS LINKED"
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 "$WORK/testcat"
