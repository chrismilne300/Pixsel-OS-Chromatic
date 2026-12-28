#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
GBDK="$(realpath "${1:?GBDK 4.4.0 path}")"
SAMEBOY="$(realpath "${2:?SameBoy shared library path}")"
PROVIDER="$(realpath "${3:-../paired}")"
native=../../chr-r17/native
python "$native/src/prepare_fixture.py" ../../chr-r16/fs
python prepare_assets.py ../../chr-r15/milo native_assets.h
printf '%s  %s\n' fc6fc795f42d1ba4bbadf808baa5ab7ccab3cef90ae5dd3c63f55aba122b4f80 "$PROVIDER/r19_provider.c" 28a89ae016146cc24a4741de77c2097c48100f581a82928de18fda33c3ec57ce "$PROVIDER/r19_provider.h" | sha256sum -c -
"$GBDK/bin/lcc" -DR19_FIXTURE -DR19_OFFLINE_TEST -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-j -I. -I"$native/src" -I"$native/build/txt/include" -I"$native/build" -I"$PROVIDER" -o paired/PXR19P.gb paired/paired_menu.c paired/paired_transport.c "$PROVIDER/r19_provider.c" "$native/src/r17_catalogue.c" "$native/build/txt/src/pff.c"
if grep -Eq '(_disk_writep|_pf_write|_pf_read$|_pf_lseek)' paired/PXR19P.noi; then exit 1; fi
cd paired
python - <<'PY'
from pathlib import Path
s=Path('../test_menu.py').read_text()
assert "for build in ('PXR19F','PXR19B'):" in s and "if build=='PXR19F':" in s
Path('test_paired.py').write_text(s.replace("for build in ('PXR19F','PXR19B'):", "for build in ('PXR19P',):").replace("if build=='PXR19F':","if build=='PXR19P':"))
PY
python test_paired.py "$SAMEBOY"
python compare_visual.py
sha256sum PXR19P.gb PXR19P.map evidence/menu-receipt.json evidence/visual-comparison.json
