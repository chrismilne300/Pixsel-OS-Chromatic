#!/bin/bash
# Internal synthetic fixture only. DO NOT install this ROM on hardware.
# Args: extracted GBDK4.4.0, SameBoy .so, R26 catalogue workspace,
#       exact prepared R17 native, R27 native, R19 native menu, R15 Milo art.
set -euo pipefail
GBDK=$(realpath "$1"); SAMEBOY=$(realpath "$2"); R26=$(realpath "$3"); R17=$(realpath "$4"); R27=$(realpath "$5"); R19=$(realpath "$6"); R15=$(realpath "$7")
cd "$(dirname "$0")"
mkdir -p r19-menu fixture_build temp
export TMPDIR="$PWD/temp"
if [[ "$R19" != "$PWD/r19-menu" ]]; then cp "$R19"/{test_menu.py,catalogue_menu.c,prepare_assets.py} r19-menu; fi
[[ $(sha256sum "$SAMEBOY" | cut -d' ' -f1) == 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c ]]
[[ $(sha256sum r19-menu/catalogue_menu.c | cut -d' ' -f1) == a42a1ac5efe21dc72756af0aef55f2ada2bc50db7d430f18b6eac3b2dd99a0b7 ]]
python r19-menu/prepare_assets.py "$R15" native_assets.h
python "$R27/generate_fixture.py" "$R26" fixture_build
cc="$GBDK/bin/lcc"
includes=(-I. -Ir19-menu -I"$R27" -I"$R17/src" -I"$R17/build/txt/include" -Ifixture_build)
"$cc" "${includes[@]}" -DR19_FIXTURE -c catalogue_wrapper.c -o fixture_build/menu_ui.o
"$cc" "${includes[@]}" -DR27_DIRECT_FIXTURE -c "$R27/native_bridge.c" -o fixture_build/menu_bridge.o
"$cc" "${includes[@]}" -c "$R17/src/r17_catalogue.c" -o fixture_build/menu_catalogue.o
"$cc" "${includes[@]}" -c "$R17/build/txt/src/pff.c" -o fixture_build/menu_pff.o
"$cc" -Wm-yc -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-y -Wl-w -Wl-b_CODE=0x1200 -Wl-b_DATA=0xc100 -Wl-g_shadow_OAM=0xc800 -o PXR19F.gb fixture_build/menu_ui.o fixture_build/menu_bridge.o fixture_build/menu_catalogue.o fixture_build/menu_pff.o
python adapt_menu_test.py
python test_menu_adapted.py "$SAMEBOY"
sha256sum PXR19F.gb PXR19F.map evidence/menu-receipt.json
