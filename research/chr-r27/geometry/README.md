# R27 strict FAT32 geometry preflight — native fixture-only qualification

Date 2026-12-28. This is a narrowly bounded original C port of **geometry()**
from the existing R06 fixture policy, not an implementation of a filesystem
driver. No physical attachment or media read, no payload read/write, no output
GBOS or hardware-test build. **Not yet integrated** into the R27 native
catalogue; integration must separately test the already verified provider
and sticky failure path. Inputs to this preflight must come from a separately
verified full-sector callback and private buffer of at least 512 bytes.

## Behavior / limits

- Explicit superfloppy or one-entry FAT32 MBR (partition types 0B/0C;
  legal boot flag, all other entries entirely zero). No auto-guess.
- Bounds-check start/count, use boot signature/jump, 512 B sector, cluster sizes
  1/2/4/8/16/32/64, nonzero reserved/FAT size, two mirrored FATs required
  by configuration, FAT32-only BPB fields/zero version and matching hidden
  sectors. This check does **not read both FAT mirrors**.
- Reject invalid volume bounds, FAT32 cluster range, insufficient FAT table
  entries and root cluster outside volume.
- Overflow-safe subtraction checks before additions; ceil((clusters+2)/128)
  instead of multiplying FAT size. Capacity deliberately narrower than R06:
  1..UINT32_MAX sectors and representable exclusive end. Original Python
  accepted 2^32 sectors; C API cannot represent it, so reject it at the caller
  (do not cast 2^32 to zero). Invalid kind/zero capacity reject before reads,
  unlike R06 invalid format which first reads LBA 0.
- At most two verified sector callbacks. Caller must independently bound
  actual medium capacity, enforce allowed metadata and two complete reads;
  callback returns 1 on complete accepted sector, 0 on failure.
- Geometry output cleared at entry and never partially published; output,
  scratch and caller state must be separate, nonoverlapping.
- This is not FAT mirror/chain validation, metadata allowlisting, duplicate
  alias checks, file allocation safety or electrical CRC. Reuse R20 chain
  planner and prior provider rather than infer safety from valid geometry.

## Provenance and reproduction

- Exact R06 source SHA256
  `739a9025a12b897c7646aec5e3c1696e43ec8cf09d763ace401689e0e039c806`
  from R16 fs/diagnostics/chr_r06_fat32_model.py, unchanged R02 verifier.
- GBDK 4.4.0 archive SHA256
  `8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad`;
  lcc 2.0 2025/05/19.
- Pinned R22 token-helper script source
  `8a90cde2e0a7b21da3b103f7b5c8fb5427bb5629e986f7cc62127cf76d546879`
  used solely to derive exact existing SameBoy ctypes bindings, not stock
  archive source. SameBoy dynamic library SHA256
  `314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c`.
  DMG_B model 2, CGB_E model 0x205 from pinned library source Core/model.h.
- Python 3.12.16 and GCC 14.2.0.

In a disposable host folder, regenerate exact test expectations from R06:
```sh
python generate_vectors.py /absolute/path/r16/fs/diagnostics .
gcc -std=c99 -Wall -Wextra -Werror -Wconversion -fPIC -shared geometry.c -o geometry.so
python test_host.py "$(pwd)"
gcc -std=c99 -Wall -Wextra -Werror -Wconversion -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie geometry.c test_vectors.c -o host_curated
ASAN_OPTIONS=detect_leaks=0 ./host_curated
/path/to/gbdk/bin/lcc -o native.gb -Wl-m geometry.c test_vectors.c
python replay_native.py native.gb /absolute/path/libsameboy.so /absolute/path/r22/timeout/token_helper_replay.py
rm native.gb
```
The native fixture is transient and **not** a hardware diagnostic; do not copy
to cartridge. No owner archive required for geometry tests. Retained receipts:
`host_receipt.json`, `sanitizer_receipt.txt`, `native_receipt.json`.
Generate vectors.h/vectors.json, no need to duplicate exact derived fixture data.
No native binary supplied.

## Measured results

- Host ctypes: 301 R06-oracle comparisons (11 valid, 290 invalid; 250 seeded
  BPB mutations included). All output fields identical, exact expected read
  addresses and counts, canaries intact. Test includes near-maximum valid
  partition, overflowing partition, max representable capacity, cluster-count
  upper bound, FAT capacity rounding, zero/unsupported format, missing sectors.
- GCC sanitizers: 51 curated vectors pass, no sanitizer findings. Leak detection
  disabled due to previous sandbox constraints. No native heap.
- Native SameBoy: same 51 curated expected vectors in each DMG_B and CGB_E
  model, with explicitly poisoned receipt prior to each run to reject stale
  completion. Each 413,879 steps, failure index 0; WRAM receipt 50584737003320,
  geometry structure 32 bytes, initialized SP minimum DF7A. Zero attempted
  cartridge/serial writes and zero external cartridge reads.
- Standalone test linker _CODE 9499 bytes (test vectors included), _DATA 535
  bytes. Not a measured isolated production integration cost.
  Transient test ROM SHA256
  `863c8c35bcce7c7b2b305738c5841214aa66a6caa03759bdbf0b982940e6503e`.

No SDcard provenance or physical map, startup/recovery, CRC/cleanup proof.
Native integration must still be tested without invoking actual hardware.
