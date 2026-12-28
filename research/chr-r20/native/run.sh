#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
GBDK="$(realpath "${1:?path to pinned GBDK 4.4.0}")"
SAMEBOY="$(realpath "${2:?path to pinned SameBoy shared object}")"
menu="$(realpath "${3:?path to R19 native menu source}")"
native="$(realpath "${4:?path to R17 native source/build fixture}")"
provider="$(realpath "${5:?path to R19 paired provider source}")"
trap 'rm -f linked.gb' EXIT
printf '%s  %s\n' fc6fc795f42d1ba4bbadf808baa5ab7ccab3cef90ae5dd3c63f55aba122b4f80 "$provider/r19_provider.c" 28a89ae016146cc24a4741de77c2097c48100f581a82928de18fda33c3ec57ce "$provider/r19_provider.h" | sha256sum -c -
"$GBDK/bin/lcc" -DR19_FIXTURE -DR19_OFFLINE_TEST -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-b_CODE=0x0940 -Wl-m -Wl-j -I"$menu" -I"$native/src" -I"$native/build/txt/include" -I"$native/build" -I"$provider" -o linked.gb r20_menu.c "$menu/paired/paired_transport.c" "$provider/r19_provider.c" "$native/src/r17_catalogue.c" "$native/build/txt/src/pff.c" >build.log 2>&1
if grep -Eq '(_disk_writep|_pf_write|_pf_read$|_pf_lseek)' linked.noi; then exit 1; fi
python test_overlay.py "$SAMEBOY" | tee test.log
python compare_visual.py "$menu/paired/evidence" | tee visual.log
python make_atlas.py
sha256sum "$GBDK/bin/lcc" "$SAMEBOY" "$menu/catalogue_menu.c" "$menu/native_assets.h" "$menu/paired/paired_transport.c" "$native/src/r17_catalogue.c" "$native/build/txt/src/pff.c" "$native/build/r17_fixture.h" >dependency-sha256.txt
sha256sum r20_menu.c overlay_fixture.py test_overlay.py compare_visual.py make_atlas.py run.sh evidence/menu-receipt.json evidence/visual-comparison.json evidence/R20-sameboy-atlas.png >artifact-sha256.txt
