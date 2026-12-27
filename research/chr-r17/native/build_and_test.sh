#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
R16_DIR="${1:-/tmp/chr-r16/fs}"
GBDK="${2:-$PWD/toolchain/gbdk}"
SAMEBOY="${3:-/workspace/scratch/558ac04613fa/chr-r14/diag/sameboy-v1.0.5/libsameboy.so}"
rm -rf build
mkdir build
{
  echo "GBDK path $GBDK"
  "$GBDK/bin/lcc" -v 2>&1 | head -n 3 || true
  "$GBDK/bin/sdcc" --version
  python src/prepare_fixture.py "$R16_DIR"
  gcc -std=c99 -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined -fno-pie -no-pie -Ibuild/host-shim -Ibuild/txt/include -Ibuild -Isrc src/r17_catalogue.c src/r17_fixture_test.c build/txt/src/pff.c -o build/test_host
  # Sandbox ptrace disallows LeakSanitizer; address and UB checks still active.
  ASAN_OPTIONS=detect_leaks=0 build/test_host
  "$GBDK/bin/lcc" -DNATIVE_TEST -Wm-yt0 -Wm-yo2 -Wm-ya0 -Wl-m -Wl-j -Isrc -Ibuild/txt/include -Ibuild -o build/R17_FIXTURE_ONLY.gb src/r17_catalogue.c src/r17_fixture_test.c build/txt/src/pff.c
  # Linker symbol file, no callable disk writes or filesystem writes.
  if grep -E '(_disk_writep|_pf_write|_pf_read$|_pf_lseek)' build/R17_FIXTURE_ONLY.noi; then echo "Unwanted write/file data API linked";exit 1; fi
  grep -E '^(_CODE|_DATA|_INITIALIZED|_HOME)' build/R17_FIXTURE_ONLY.map
  python src/run_sameboy.py "$SAMEBOY" build/R17_FIXTURE_ONLY.gb sameboy-receipt.json
  sha256sum src/* build/R17_FIXTURE_ONLY.gb build/R17_FIXTURE_ONLY.map build/r17_fixture.h sameboy-receipt.json
} 2>&1 | tee test-results.txt
