#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
GBDK="$(realpath "${1:?Path to extracted GBDK 4.4.0}")"
SAMEBOY="$(realpath "${2:?Path to SameBoy v1.0.5 shared library}")"
native=../../chr-r17/native
r16=../../chr-r16/fs
python "$native/src/prepare_fixture.py" "$r16"
python prepare_assets.py ../../chr-r15/milo native_assets.h
for b in F B; do
  if [ "$b" = F ]; then flag=-DR19_FIXTURE; provider=menu_fixture_provider.c; else flag=; provider=../kaico_provider.c; fi
  "$GBDK/bin/lcc" $flag -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-j -I. -I"$native/src" -I"$native/build/txt/include" -I"$native/build" -o "PXR19$b.gb" catalogue_menu.c "$provider" "$native/src/r17_catalogue.c" "$native/build/txt/src/pff.c"
  if grep -Eq '(_disk_writep|_pf_write|_pf_read$|_pf_lseek)' "PXR19$b.noi"; then echo "Unexpected write/read payload API linked";exit 1;fi
done
python test_menu.py "$SAMEBOY"
sha256sum PXR19{B,F}.gb PXR19{B,F}.map evidence/menu-receipt.json
