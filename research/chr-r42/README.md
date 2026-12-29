# CHR-R42 — Magic Trick / Kaico / Pixsel Link integration
29 December 2026. Research branch dev/chr-r32; starting checkpoint R41 commit 5feb16cb6509da1f75ae9834ac5a15a2ce44af35.

## Scope and decision
Reuse prior Kaico work rather than inventing a sector protocol. Keep official Chromatic MCU/FPGA firmware intact. No device writes, no live saves, no new physical test build, no external network connection; no firmware was installed. This is independent host qualification, not a claim of working wireless transfer on real hardware.

## Source provenance and recovery
- Magic Trick v1.0.0-beta.40, https://github.com/agentichunter-blip/magic-trick/tree/9dc18ecb9a589351354b14075f31cc36bcf046de. The GPL-3.0 upstream files remain referenced, not vendored. Follow license obligations if distributing derivatives. Reuse pinned Target/WifiTarget frames, session, list, file read, checksum. installer/library.py Git blob 4fc52915ef4a624667d9b08b0eb717f54f165163. See R41 and link/REPORT.md.
- Existing R29/R34/R37 transport and mode evidence recovered and checked by kaico/trace_gate.py; six exact input blobs and reproduction recorded in kaico/README.md. Prior native traces are historical, not executed against a physical cartridge.
- Exact R40 source archive research/chr-r40/source-and-evidence.tar.gz.b64, Git blob dcd8df77113924fb0bb4b03a49ba904974660052; decoded compressed artifact SHA256 bfe9d41ead749542827f6b19b64cb4df32540e4fa0ea886f64aacab89f2479e1. Reused unchanged list/list.c, geometry/geometry.c, chain/chain.c, integrated/catalogue.c and their headers.
- Existing Pixsel Link Lab18N Android source and profile provenance in link/REPORT.md. New plain Java gateway is a separable seam, not replacement of application or shipped APK.

## New actual host work
The R42 C adapter consumes sector callbacks, mounts FAT32, lists root ROM entries, enters a selected one-level 8.3 directory and reads complete file bytes from a preflighted fragmented cluster chain. Rejects root/current-directory overlapping extents, mirror discrepancy, invalid geometry, unexpected EOC and callback failure; on failed data read the output is cleared and operation latched. Host-only provider opens a regular file read-only, refuses device nodes/symlinks and tracks snapshot metadata. Bounds: 8 MiB file limit, existing R40 catalogue and chain bounds; one directory level, short alias for directory navigation, long file names supported. It is not a general filesystem checker (does not detect all crosslinks across unrelated files), nor a handheld RAM-budgeted reader.

The integration test supplies an in-process mock HTTP endpoint backed by this C reader and synthetic actual FAT sectors. Exact upstream WifiTarget via new read-only Pixsel Link guard pairs, selects fixture media, queries listing of root and GB, reads selected file, verifies CRC+size and compares SHA256 to original bytes. Proposed media ID/epoch guards are new Pixsel extension, not implemented in Magic Trick beta40 stock server. No sockets, no physical media. Fixture ROM-named payload bytes are synthetic, not runnable games or user's ROMs.

## Executed checks

83 host checks across six suites, not 83 hardware tests.
| Suite | Result | Evidence |
|---|---|---|
| Magic Trick cart transport source/contract | 5/5 | transport/test_contract.log |
| Kaico pinned receipt/mutation gate | 18/18 | kaico/test_trace_gate.log |
| FAT32 C reader + file image | 10/10 | image/receipt.json |
| Pixsel Link exact upstream client fixture | 27/27 | link/host-test.log |
| Pixsel Link Java standalone gateway | 18/18 | link/java-test.log |
| Upstream client + R40 C + FAT32 image end-to-end | 5/5 | image/link_receipt.json |

Root synthetic listing ALPHA.GB (32768 bytes), Pixsel Lab Demo.gbc (32768 bytes), GB/MILO.GBC (32769 bytes); fragmented chains, name change on new fixture, missing media and corrupt metadata checks. Initial positive case used 274 sector reads; image SHA256 unchanged 05ef90e99f9da7823fee40c4cbe69ba58f1daad0e4ebd8835eaccc91866a0dea. End-to-end: 29 mocked request calls, 668 image sector reads, exact matching file readback, absent media and epoch change fail closed. All results detected by assertions, not manually assigned.
 
## Reproduce
Save pinned R40 archive file, base64-decode, verify SHA256, extract into image/r40 (archive has list/, geometry/, chain/, integrated/, native/ directories). With GCC and Python 3, inside research/chr-r42/image:
```sh
gcc -std=c11 -Wall -Wextra -Werror -shared -fPIC -O2 -Ir40/list -Ir40/geometry -Ir40/chain -Ir40/integrated -o image_reader.so image_reader.c r40/list/list.c r40/geometry/geometry.c r40/chain/chain.c r40/integrated/catalogue.c
python fixture_test.py
python link_image_test.py ../link /path/to/pinned/magic-trick/installer/library.py
```
See kaico/README.md and link/REPORT.md for other reproducible checks.

## Physical gate and proposed first real diagnostic
Stock Kaico menu already lists files in user photos; Pixsel R36C displays cache only. R17P ordinary entry remains inconclusive; D3 on 4 GB card not diagnosed. Existing 8 GB card works in stock. R37/R34 prior modeled traces show selector 7 normal game versus 2 SD mode; even stock read attempts use cartridge-window stores. The FPGA's generic Magic Trick cartridge read is not Kaico SD sector read. See transport/README.md for five verified source blobs, exact line references and restricted host contract. It uses incrementing cart addresses and overloaded commands; do not send arbitrary command values, mapper writes or cart exit operations as a read-only diagnostic. Both MCU direct SD and cartridge interfaces must remain distinct. No automatic mode switch or manual register probe authorized.

Next: recover/authenticate matching original Kaico OS entry and decode, qualify recovery-safe sector-read transaction and exact media identity. Only then on a backed-up sacrificial card, compare one independently captured known sector to its PC image; read a fresh small directory containing uniquely named original homebrew, independently compare size/hash, repeat following a PC-side name change and cold start, with absent-card negative case. No user action requested now. Wireless bridge, live Android Wi-Fi client, box art/name metadata and physical upload remain future; don't advertise a cache or internal SD listing as actual Kaico access. No write capability is exposed.
