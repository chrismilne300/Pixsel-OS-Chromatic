# CHR-R44 — host-only Pixsel Link ROM upload and verified readback

## Source reuse

- Exact Magic Trick v1.0.0-beta.40 upstream commit 9dc18ecb9a589351354b14075f31cc36bcf046de.
- `mcu/main/wifi_file_store.c` Git blob ee10c01f3be705e5a434d24104c688d2496a81a1 and `wifi_file_store.h` blob 01aa305de052172e0d7151688953c447542e9336. Compiled unchanged via a small opaque ABI allocator. Both hashes checked by the Python test.
- Exact existing upstream `installer/library.py` Git blob 4fc52915ef4a624667d9b08b0eb717f54f165163; loaded using R42's existing audited class extraction, with network opener substituted by a controlled in-process Endpoint. Uses actual WifiTarget.put, read, crc and list. No network stack, device address or transport opener executed.
- `mcu/main/wifi_files.c` Git blob 40daa237af5d96ceffca80ee980c6154dd7ad004, retrieved at pinned commit. Lines 353–388: authenticates, checks size/path/destination, stages in 2 KiB writes (1 KiB allocation fallback), aborts incomplete/stopped transfer, flushes and publishes on success, replies HTTP 201 and {\"ok\":true}. Source audit not MCU execution. WifiFile_Finish tests absent final then renames temp; its own comment assumes exclusive media ownership. Not proven safe against external writers; host fixture single-thread and case-fold collision guard added.
- Exact prior project files `research/chr-r42/link/pixsel_readonly.py`, `research/chr-r42/link/android/com/pixsel/link/lab18n/ReadOnlyMediaGateway.java`, `research/chr-r43/link/android/com/pixsel/link/lab18n/FixtureWifiWire.java` (R43 commit 6cfa78a59143ca1f905ff535fc6bb2e1e23504ab). No changes made to either existing read-only seam. New Java class wraps R43 read-only adapter with a separate fixture commit callback.
- Input ROMs from existing Pixsel owner artifacts (no binaries republished): PXR36C.gb, 32768 bytes, SHA-256 b1524504907ebf8539d3a8fa268a40212b8e1257d3f2e1bac683d5a190706c59 and PXR37C.gb, 32768 bytes, SHA-256 a9f121c8b4d59adff8fd3659468a0fc0da2cf1e7d51669d3b3aeceeeed22acf7. Read-only copies recovered for R43, rechecked before tests.

## New integration rehearsal

`fixture_upload.py` is separate host-only upload orchestration. It owns a disposable temporary root, precreates GB directory, never accepts an arbitrary destination/device path. R42 original read-only client still refuses mutations. Proposed separate fixture upload grant plus exact endpoint type permits exactly one pre-authorized PUT of a nonempty GB/GBC file up to 8 MiB, path restricted to a single pre-existing GB directory, ASCII names, exact pinned media ID and epoch. The media read_only=true field refers to the unchanged read capability; the extra upload grant exists only inside this explicitly created writable host fixture. Neither label nor token authenticates real media. Content actual upstream PUT construction with original R42 GET/media/list guard. No automatic retry, remove, overwrite, folder creation, save, flash or physical backend. Fresh target listing, casefold conflict checks, then upload; actual C WifiFile_Write stages data in 2 KiB chunks. C commit ack uses upstream schema/status; receipt is only issued after fresh media check, fresh list, full verified readback through R42/upstream with checksum and byte equality, and SHA-256. Wrong ack or post-commit error reports unverified and does not delete a possibly published file: human reconciliation is required. Pre-commit cancellation/failure aborts temp. No arbitrary backend injection exposed for Python endpoint.

Java `FixtureRomTransfer` composes unchanged R43 wire and R42 gateway, checks media/list/no-overwrite, then invokes a typed fixture commit callback (not HTTP PUT, not C-connected), checks receipt and full readback, then closes (one-shot). Its test supplies a controlled in-memory commit/read fixture and actual PXR37C bytes. No Android build/deployment, no sockets. This verifies app-facing sequencing, not actual wireless transport or cartridge writing.

## Executed results

- Python/C integration: **26/26** cases passed, see tests.log and receipt.json. Each positive used 15 mocked calls, 16 actual C writes (2 KiB each), one publication. PXR36C verified crc32 ccd2cd34, PXR37C verified crc32 0844194f. SHA-256 exactly matches input. Existing Keep.gb unchanged. Negative checks: exact/case-fold conflicts, traversal, invalid type/directory/hidden/empty, cancel/timeout/failed C write/short stream, absent and changed epoch, exact/casefold collision immediately before commit, stale media ID before/during terminal ack, lost/bad ack, bad readback, unauthorized PUT, arbitrary backend. Precommit errors leave zero staging or target files (except intentionally introduced collision), postcommit errors retain committed file but issue no receipt and do not auto-retry. Timeout and cancellation injected in host, not real network faults. Short/failure tests execute actual C size check and abort. Linked against host libc; no FAT32 physical rename/power-loss guarantee.
- Java orchestration: **11/11** checks passed, see java.log. Original ROM upload/readback, close/no retry, three invalid destinations, abort, stale after commit, wrong ack, corrupt readback, stale media before write, physical qualification refused. Java mock is independent of Python/C.
- Total 37 executed host cases; no hardware operations and no firmware deployment.

## Reproduce

Keep source under user-owned project, upstream files recovered externally by exact revisions; no original ROMs, compiled C library/classes or upstream code distributed here. With Python 3/GCC and OpenJDK compiler module:

```sh
python test_fixture_upload.py /path/to/chr-r42/link /path/to/magic-trick/mcu/main /path/to/magic-trick/installer/library.py /path/to/PXR36C.gb /path/to/PXR37C.gb
BASE=/path/to/chr-r42/link/android
NEW=/path/to/chr-r43/link/android
PKG=com/pixsel/link/lab18n
CLASS=$(mktemp -d)
java "$BASE/BuildHost.java" -d "$CLASS" "$BASE/$PKG/ReadOnlyMediaGateway.java" "$NEW/$PKG/FixtureWifiWire.java" "android/$PKG/FixtureRomTransfer.java" "android/$PKG/TestFixtureRomTransfer.java"
java -cp "$CLASS" com.pixsel.link.lab18n.TestFixtureRomTransfer /path/to/PXR37C.gb
```

## Physical gate and limitations

Magic Trick's original file store is for its own mounted internal/S-D filesystem. This is not a Kaico FAT writer. R44 model does not solve physical mapper state, actual Kaico SD file writes, FAT allocation, sector ordering, card removal/power loss, firmware API support or authenticated wireless transport; no device calls occurred. Source's rename check depends on exclusive ownership. Future hardware progression must first independently demonstrate correct native SD sector **read** and identity with exact known marker/file bytes. Only if a safe recoverable physical file write backend is later explicitly qualified on a backed-up sacrificial card should we validate allocation, temporary publication, verification and crash recovery. The working stock firmware and existing saves remain protected. Don't use the fixture grant or its protocol as hardware authorization.
