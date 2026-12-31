PIXSEL OS - CHROMATIC DIAGNOSTICS R06A / CHR-R67A
31 December 2026

IDENTITY-ONLY RESEARCH FPGA - COMPILE ONLY.
Keep the Chromatic switched off and physically disconnected from USB.
Extract into a new folder, run Start-Build-R06A.cmd, and enter:
DISCONNECTED BUILD IDENTITY

This reuses the successful R05 build mechanism and exact public reference
source dced03649d4f5accd95847531180d1219d0ba937. The same MiSTer submodule,
92 original source/project pins, exact installed Gowin compiler, and narrow
disabled reporting-option delta are checked. Only three additional
source files are replaced, each checked against original and replacement
SHA256 and Git blob hashes. R06 compiled through synthesis, but Gowin
rejected two multicycle exceptions for absent cartridge-input registers.
R06A deletes precisely original SDC lines 51 and 52 only after the exact
isolated top is verified. Original and patched SDC hashes are checked.
Physical constraints and every other timing constraint stay unchanged.

The new vendor endpoint is not a FlashGBX-compatible cartridge driver.
Its unique identifier is PIXSEL-R67-ID. It has no cartridge-facing ports.
Power, shifter enable, native emulator cartridge-ready and read-data are
hard-tied inactive at the top level. Original board-specific OFF-state
levels are reused with all owner control inputs tied to idle. This does
not establish actual voltages, transition behavior or board recovery.
Other stock subsystems/USB interfaces are retained, not validated or
approved for use by this research build.

The reference R05 had two reported recovery failures on PSRAM reset,
classified in the setup TNS summary. R06A retains disabled unsafe cartridge
control paths and rechecks actual timing; two obsolete exceptions removed,
no new exceptions or relaxed clocks.
Do NOT assume timing closure until the new reports are reviewed.

NO PROGRAMMER, USB, CARTRIDGE, SD, FLASH OR SAVE ACTIONS ARE PERFORMED.
DO NOT LOAD any generated file. No generic FlashGBX host software.
Send only CHR-R67A-build-report.json first; we will request reports as needed.
All later hardware stages remain blocked pending separate approval.

Source: https://github.com/fredemmott/chromatic-flashgbx-fpga/tree/dced03649d4f5accd95847531180d1219d0ba937
Original GPLv3 license included; modified files are complete source, the
exact remaining corresponding public source and submodule are pinned in
the manifest. Research source and test history:
https://github.com/chrismilne300/Pixsel-OS-Chromatic/tree/dev/chr-r32/research/chr-r67a
