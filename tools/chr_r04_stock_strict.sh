#!/usr/bin/env bash
# Disposable hosted container only: no attached hardware, no flash or deployment.
set -euo pipefail
: "${IDF_PATH:?}"
test "$(git -C "$IDF_PATH" rev-parse HEAD)" = e0991facf5ecb362af6aac1fae972139eb38d2e4
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
# Upstream historical candidate, not claimed to be ModRetro's exact manager version.
# ESP-IDF's core Python requirements remain enforced. The original SDK constraint
# file is recorded; its package-version constraint is intentionally not used
# for this isolated compatibility experiment. Record before/after and pip check.
echo "BASE_PYTHON_ENV"
python -m pip freeze
python -m pip download --no-deps --only-binary=:all: -d "$tmp" idf-component-manager==2.0.0
wheel="$tmp/idf_component_manager-2.0.0-py3-none-any.whl"
echo "d35e77e44533e7814d7d23645c61107c00810c4ff94ce6edefb5b657f84654d6  $wheel" | sha256sum -c -
python -m pip install --only-binary=:all: "$wheel" 'pydantic==2.9.2' 'pydantic-settings==2.5.2'
python -m pip check
echo "CANDIDATE_PYTHON_ENV"
python -m pip freeze
export IDF_PYTHON_CHECK_CONSTRAINTS=no
echo "CHR_R04_EXPLICIT_CANDIDATE: SDK constraints check disabled in disposable container only; pip check passed"
python - <<'PY'
from importlib.metadata import version
from idf_component_tools.lock.manager import FORMAT_VERSION
assert version("idf-component-manager") == "2.0.0"
assert FORMAT_VERSION == "2.0.0"
print("COMPONENT_MANAGER="+version("idf-component-manager")+" LOCK_FORMAT="+FORMAT_VERSION)
PY
idf.py --version
git -C "$IDF_PATH" submodule status --recursive
git clone --no-checkout https://github.com/ModRetro/oss-chromatic-console-mcu.git "$tmp/project"
git -C "$tmp/project" checkout --detach 63ed3b62b16768ad2415c9e3b865b438ca40fcc6
cd "$tmp/project"
test "$(git rev-parse HEAD)" = 63ed3b62b16768ad2415c9e3b865b438ca40fcc6
test -z "$(git status --porcelain --untracked-files=no)"
echo "STOCK_MCU_COMMIT=$(git rev-parse HEAD)"
echo "f82d0aa8d5404d1cd3042cb569bdaf8a6e3638cf7e23951252bdd8b0f7ef2f08  dependencies.lock" | sha256sum -c -
cp dependencies.lock "$tmp/original.lock"
lock_gate() {
  echo "ORIGINAL_LOCK_SHA=$(sha256sum "$tmp/original.lock" | cut -d' ' -f1)"
  echo "CURRENT_LOCK_SHA=$(sha256sum dependencies.lock | cut -d' ' -f1)"
  if ! cmp -s "$tmp/original.lock" dependencies.lock; then
    diff -u "$tmp/original.lock" dependencies.lock || true
    echo "STRICT_LOCK_FAIL"
    return 1
  fi
  echo "STRICT_LOCK_PASS"
}
component_gate() {
  python - <<'PY'
from idf_component_tools.hash_tools.validate_managed_component import validate_managed_component_by_hashdir, validate_managed_component_by_hashfile
root="managed_components/lvgl__lvgl"
expected="d7c1ac037ae6e85d94897f807d6e7ba0946a83e720074fc95a4f6241da9f9f53"
assert validate_managed_component_by_hashfile(root, expected), "component hash marker mismatch"
assert validate_managed_component_by_hashdir(root, expected), "component contents mismatch"
print("LVGL_CONTENT_HASH_PASS="+expected)
PY
}
# Stock source already targets ESP32, avoid writing target config through set-target.
export IDF_TARGET=esp32
idf.py reconfigure
lock_gate
component_gate
idf.py build
idf.py size
lock_gate
component_gate
git diff --exit-code -- .
test -z "$(git status --porcelain --untracked-files=no)"
echo "STOCK_TRACKED_SOURCE_CLEAN"
find build -maxdepth 2 -type f \( -name '*.bin' -o -name '*.elf' -o -name '*.map' \) -print0 | sort -z | xargs -0 -r sha256sum
echo "CHR_R04_STRICT_STOCK_BUILD_PASS"
