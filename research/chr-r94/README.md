# CHR-R94 — X7 read-only firmware source boundary and generic SRAM session model

2027-01-01. Parent CHR-R93 `c98d2e4330db9210124a65aef113b8aef09e0cc7` on dev/chr-r32. Source overlay, actual native C host tests and synthetic bridge tests only. No console/cartridge access, firmware load, persistent changes, or hardware package.

## Reuse and scope

- [R93](../chr-r93/README.md) recovered the upstream FAT32 reader and tested independent catalogue and payload reads without writes. R94 connects it to the existing Shiny Relay SD abstraction in an injected session. [ChroMagician](../../tools/cartridge_manager/chroma.py) remains the separate original-cartridge backup protocol; no new incompatible implementation or firmware merger.
- Reuse exact [Shiny Relay f38b41d](https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600) GPLv3 source, including its existing preassembled read-only SM83 array, probe, native X7 worker, host tests and pipeline. Preserve applicable [notices](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/NOTICE.md). No external source or ROM data is committed; the generator applies narrow source replacements to pinned upstream files in a fresh overlay. All 34 input Git blob IDs retrieved from the upstream connector were independently verified; [SHA-256 pins](pins.json) retained. No FPGA source or mapping changes.
- The upstream firmware has both a read-only USB X7 probe and separate write-capable probe plus wireless/on-device X7 writer. The overlay explicitly refuses mode 3 before allocation or cartridge-cycle callbacks; stale mode 3 selects only the existing read-only image. Rejects X7 download destination and X7_Save before NVS/flash/bridge I/O. Also disables CfDev_X7Start before its power/PSRAM checks and removes the write probe console selection/usage. This restricts **X7-specific entry points only**. Do not claim global read-only firmware, general cartridge writer isolation, device-side electrical safety or that all network operations are disabled. The original code remains available in the upstream checkout, unchanged. R92/R93 working PC card-reader features remain unchanged.

## Reproduce

`python3 -B research/chr-r94/build_readonly.py /path/to/pinned/shinyrelay`

Compiles the actual upstream cf_esp host test baseline and adapted overlay test, plus the actual modified cf_x7 controller with production headers and linker section GC. The worker gate test intentionally does not link any external I/O implementations, so reachable calls to missing external I/O would fail linking. This does not compile the complete MCU or cf_dev translation unit; cf_dev changes are source-shape guarded, not runtime tested. It does not reassemble the SM83 binary or simulate the full FPGA. Generated host executables are temporary and not firmware.

To generate exactly three source-only overlay files into a new directory outside the upstream tree:

`python3 -B research/chr-r94/build_readonly.py /path/to/pinned/shinyrelay --overlay /path/to/new-overlay`

This never invokes a firmware installer or programmer. Do not apply the overlay to a production or previously installed firmware. [Generated overlay hashes](overlay-test.txt), [native test receipt](native-tests.txt).

## Generic SRAM session

[readonly_session.py](../../tools/cartridge_manager/readonly_session.py) uses an injected confirmed read-only bridge with a restricted operation allowlist. A prior independently established full 128 KiB SRAM reference is mandatory; reuse upstream generic backup capability with two durable captures, compare every byte to that external reference before SD initialization, then use R93 catalogue or payload reads. Read SRAM a third time, preserve the bytes including any mismatch, require exact equality, then request the existing exit handshake. Only after that returns does the model return verified bytes/catalogue. Reference provenance and any physical timeout/abort/exit behavior are not established. In an error the model requests no automatic exit/retry; do not use on live hardware. The test fixture's synthetic non-Pokemon bytes are not replacement hardware save data. No bypass of R92 live-path game-specific guard, no live CLI and no physical SRAM access approved.

From tools/cartridge_manager:

`PIXSEL_SHINY_TOOLS=/path/to/shinyrelay/tools python3 -B -m unittest discover -v`

[58 passed tests](host-tests.txt): all 52 R93 tests plus six session tests covering generic ROM-only read/exit, reference mismatch, missing reference and write-capability refusal, post-read mutation, failed exit, and operation refusal. Reuses actual upstream SD and FAT32 modules with the simulated bridge; ChroMagician regression tests also passed. No physical save or serial tests.

## Release gates

- Full Gowin and ESP-IDF/RGBDS build remains blocked: gw_sh, idf.py, rgbasm, rgblink and iverilog absent in this executor. Native GNU C build is not the MCU firmware build. No binary suitable for the console, no boot or normal gameplay claims.
- Pinned stock 18.14, R76, R92 and R93 retained. Exact owner-board/recovery/TCK issues from R89-R91 unchanged; no independent recovery qualification or remote programming. Need exact source checkout, licensed Gowin with USB IP, ESP-IDF 5.3.4, RGBDS and build logs; verify source overlay, read-only MCU identity/functional regressions, timing and qualified stock restoration before hardware release. No write or custom firmware install requested here.
- 64 MB owner SD remains valid for R92 card reader but incompatible with upstream direct USB SDHC profile. Prefer spare verified single-MBR FAT32 SDHC media for initial bridge (do not overwrite working card). Independent SRAM reference acquisition, general cartridge identity and exit/fault-state qualification remain open.
