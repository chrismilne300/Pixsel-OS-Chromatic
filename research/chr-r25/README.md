# CHR-R25 — composed Kaico command and read repair
Base CHR-R24 commit 268aa50df360454fdc6ba293df75b73febeb7f5d.
Status: actual CPU fixture regression, not physical SD listing, deployable ROM or firmware. No device accessed or written.

## Results
- Fast command 0B0F (read and stop path) reduced 195 to 104 bytes. 34 actual CPU trials (17 baseline +17 compact) preserve healthy byte/receive phases and abort injected readiness timeouts. 91 additional candidate bytes. Original CMD25 write caller not tested; this cannot replace stock globally without preserving/qualifying write behavior.
- Actual archived 0E5F read caller, repaired stop/copy and new 0B0F tested together, without command result stub: 12 actual CPU fixtures; failures stop transfer and invalidate cursor, healthy scripted payload 512 bytes matches reference. No physical data or CRC framing.
- Ten 0975 command caller and three remaining 021F init-clock postludes guarded; 98 actual CPU trials (49 baseline+49 repaired), including first/response byte timeouts and healthy register/stack/flag comparisons. 101 helper bytes. Full init is not tested.
- Shared candidate layout in reclaimed 0975 body 09F1–0B0E: prior 146 bytes placed contiguously, 65 regression scenarios (21 lower,9 caller,5 early init,18 command,12 CRC). Prior caller tests still stub 0B0F; CRC separate completed-buffer check.
- Extended shared layout: next 101 bytes allocated 0A83–0AE7, same guard comparison suite 98 passing, actual newly compact 0B0F connected to relocated 0E5F guards and 12 real CPU caller cases passing. Both compact routines and helpers present in fixture. Total shared composition regressions 175 executions, including baseline/repeated checks. Not 175 physical tests; no single full-startup execution or wire-CRC binding. 247 of 286 candidate bytes allocated, 39 remain in first range; 91 candidate bytes in separate second range. No physical mapping claimed.
- Stock source isolation: four exact official FPGA Git blob hashes verified, 131072 predicate combinations establish disjoint UVC/CDC index selectors, not HDL simulation or physical. COM5 open can change DTR/RTS and ESP32 state; do not open. UVC screen capture visual only and negotiated volatile state, not SD access; already-visible photo strict no-command option.
- Existing R23/R24 artwork, title, sender and Pocket Milo work preserved with no duplicate menu/application.

## Reproduction
Each agent subdirectory includes exact inputs, commands, and receipts. Composition scripts combine pinned prior source and do not output any ROM. Stage PRIOR_ROOT with research/stripped paths from CHR-R24 (see compose.py pins); also recover diagnostics/chr_r02_sector_model.py in PRIOR_ROOT/chr-r22/sector beside test_native_crc.py. Same exact owner archive and SameBoy binary as R22.
    python composition/compose.py OWNER.zip libsameboy.so PRIOR_ROOT
    python composition/compose_extended.py OWNER.zip libsameboy.so PRIOR_ROOT guards fast
Use only emulator and private fixtures. JSON receipts strip the known trailing emulator notice, not test errors. Reuse agent command and guard original assertions. 
compose.py SHA256 44ebe37d1e2f432401a5bc750afc6a6b31e52fffcf934beacecc887a7364d704
compose_extended.py SHA256 66f6951eef72bdcba317229086a218f15c5f8d2166b28aa0ab2cf61701007648
compose_receipt.json SHA256 80017e6ccdea1125b1114a6cbe36c0d127a9a66d2385eb0644b390487ff4ee1a
extended_receipt.json SHA256 eee0ddbe0315cc5701ecba2d49eb36d95df15477866130de91fc9818462bf709

## Remaining gates
1. Confirm actual fast ready status semantics and CRC trailer framing independently. Complete initialization as a continuous command state machine, regression-test stock write callers without enabling physical writes.
2. Feed complete scripted FAT32 sectors via the composed actual CPU read path into recovered R17/R19 parser, with failure propagation and no stale directory entries. Keep metadata and artwork optional. This is an emulator integration milestone only.
3. Installed cartridge revision exact match, independent volatile execution map/recovery; vendor evidence or qualified passive non-driving capture. R20 self-overwriting activation and flash-shaped marker clear remain blockers; no physical overlay deployment.
4. After user authorization and recovery qualification, independent known-sector read-only comparison, then native listing. Only after that separately qualify transfer receiver with disposable media.
No stock firmware flash, live saves, ROM writes, or physical operations.
