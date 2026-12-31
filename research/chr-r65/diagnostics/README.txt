PIXSEL OS - CHROMATIC DIAGNOSTICS R05 / CHR-R65
31 December 2026

EXPERIMENTAL FLASHGBX REFERENCE BUILD - COMPILE ONLY.
Keep Chromatic switched off and physically disconnected from USB.
Extract into new folder, run Start-Build-R05.cmd and type:
DISCONNECTED BUILD REFERENCE

The R04B stock build completed with 0 errors, positive reported worst
timing slacks, zero setup/hold violated endpoints and all 125 pin locations
matching the pinned constraints. Existing CDC warnings and external bus
assumptions still need review. The new R05 source is the exact public
FlashGBX fork dced03649d4f5accd95847531180d1219d0ba937 with pinned
MiSTer submodule. 92 verified source/project inputs (87 enabled).
The same one explicitly disabled reporting-option compatibility delta
verified in R04B is applied only after pristine source checks. The source,
configuration and compiler hashes remain pinned. A fresh checkout preserves
the original build and receipts. No diagnostic RTL changes yet.

This is not safe to load! The reference includes unqualified cartridge
access and is NOT an approved Pixsel diagnostic or replacement firmware.
No programmer, USB, flash, cartridge or SD operations are performed.
Build success only means the reference compiled; then review timing,
pinout, resources, CDC and shutdown/power isolation separately.

Send CHR-R65-build-report.json and, if requested, the local logs and
generated timing/pin reports. No generated binary needs to be loaded.
