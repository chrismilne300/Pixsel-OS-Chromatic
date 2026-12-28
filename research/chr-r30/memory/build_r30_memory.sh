#!/bin/bash
# Internal emulator-only pressure test; never install generated ROMs.
set -euo pipefail
ARCHIVE=$(realpath "$1"); GBDK=$(realpath "$2");CORE=$(realpath "$3"); LIB=$(realpath "$4"); MILO=$(realpath "$5")
cd "$(dirname "$0")"
[[ $(sha256sum "$ARCHIVE" | cut -d' ' -f1) == 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad ]]
[[ $(sha256sum "$LIB" | cut -d' ' -f1) == 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c ]]
mkdir -p temp;export TMPDIR="$PWD/temp"
python generate_art.py "$MILO"
for data in C200 C100; do
  defines=()
  [[ $data == C100 ]] && defines=(-DNEG_DATA)
  "$GBDK/bin/lcc" "${defines[@]}" -Wm-yc -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-y -Wl-w -Wl-b_CODE=0x1200 -Wl-b_DATA=0x"${data,,}" -Wl-g_shadow_OAM=0xc800 -o memory_"$data".gb memory_test.c
done
cc -O2 -I"$CORE" replay_memory.c "$LIB" -Wl,-rpath,"$(dirname "$LIB")" -o replay_memory
for data in C200 C100; do ./replay_memory memory_"$data".gb "${data,,}" memory_"$data".ppm > "$data".raw.log; done
python audit_memory.py
