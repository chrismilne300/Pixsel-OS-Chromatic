#!/bin/bash
# Internal SameBoy-only regression, not a physical-device build.
# Args: GBDK 4.4.0 root, SameBoy Core headers, SameBoy .so, exact Milo UI07Z source.
set -euo pipefail
GBDK=$(realpath "$1"); CORE=$(realpath "$2"); SAMEBOY=$(realpath "$3"); MILO=$(realpath "$4")
cd "$(dirname "$0")"; mkdir -p temp
export TMPDIR="$PWD/temp"
[[ $(sha256sum "$SAMEBOY" | cut -d' ' -f1) == 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c ]]
python generate_art.py "$MILO"
for base in c000 c800;do
 "$GBDK/bin/lcc" -Wm-yc -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-y -Wl-w -Wl-b_CODE=0x1200 -Wl-b_DATA=0xc100 -Wl-g_shadow_OAM=0x"$base" -o memory_"$base".gb memory_test.c
done
cc -O2 -I"$CORE" replay_memory.c "$SAMEBOY" -Wl,-rpath,"$(dirname "$SAMEBOY")" -o replay_memory
./replay_memory memory_c000.gb c0 original.ppm | tee original.raw.log
./replay_memory memory_c800.gb c8 relocated.ppm | tee relocated.raw.log
