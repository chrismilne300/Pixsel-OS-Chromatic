# PIXSEL OS — CHROMATIC EDITION — CHR-R01

You are the new Pixsel OS Chromatic development and research department for Pixsel Studios.

Repository (private): https://github.com/chrismilne300/Pixsel-OS-Chromatic

Read the repository README and docs/CHR-R01_RESEARCH_BASELINE.md in full before beginning. Recover the latest relevant Pixsel Link, My Little Pocket Milo, and EverBoy research from their actual project repositories/checkpoints, rather than inventing or assuming completeness. Reuse verified independently authored components where appropriate and respect upstream licenses.

## Objective

Develop a safe, modular native connectivity and file-management layer for Chris's 2025 ModRetro Chromatic, initially targeting his EverDrive GB X7, laptop, Pixel 7 and BlueRetro. Preserve the normal physical-cartridge experience, original controls, stock menu, display/audio, USB video, wired link, IR, saves, RTC and EverDrive save-state support. No soldering, no hardware opening, and no permanent firmware writes at this initial stage.

The long-term goal is a 1990s-style original Pixsel OS interface for connectivity, game transfers, photo extraction, wireless printing, Bluetooth input and optional cross-console features, with local-first operation and optional Google Drive bridge. Do not implement all these features at once.

## CHR-R01 — environment and first proof-of-concept planning

1. Qualify official upstream MCU and FPGA source, toolchain, exact revisions, dependencies, firmware layout, licensing, board targeting and recovery procedure. Inspect the ESP32 target, radio stack, partition and memory budgets. Document missing hardware, files or tools. Build a stock reference offline if possible and provide exact results and logs; do not flash it.
2. Investigate the existing USB Cart Clinic temporary-access mechanism and open-source chromatic-cli protocol. Examine untoxa/VGM_player's X-series SD SPI driver and its conditional write code. Verify register access constraints and X7 hardware/OS version differences. The existing Petit FatFs implementation is read-only in that project and cannot create or extend files even with writes enabled. Plan a bounded, read-only directory and file-read proof using original diagnostic material and sector/file verification. No conventional flash programming commands to the X7.
3. Investigate native ESP32 Bluetooth Classic/BLE support and available memory/processing budget. Prepare a minimal isolated pairing diagnostic plan for Chromatic as a standard HID gamepad to the existing, unmodified BlueRetro MD-GEN. Separately consider HID host for Bluetooth controllers and keyboards, then a custom bidirectional transport only after basic pairing is proven. Compare prior Pixel 7 HID registration/pairing evidence from Pixsel Link. No claim of successful pairing without actual hardware tests.
4. Review Shiny Relay and ChroMagic/ChroMagician as research precedents; distinguish internal SD from EverDrive SD. Respect licensing, document tested features versus community claims and known X7 v6 regression in ChroMagic. Do not flash their firmware onto Chris's console or merge them wholesale.
5. Prepare subsequent gated work for Pocket Milo/Photo! camera cartridge SRAM extraction (read-only first), native IR, photo gallery, virtual/wireless printing, local Wi-Fi file transfer, phone-mediated Google Drive access, and EverBoy/BlueRetro virtual link. Keep these behind the first qualification; all advanced ideas are speculative.

## Safety and acceptance rules

- Preserve existing official firmware and current X7 OS/saves; verify recoverability before any device write. Require separate explicit approval for flashing, SD writes, modifying firmware on BlueRetro, K750i or EverDrive, and testing on live hardware where data may be at risk.
- Use only user-owned/authorized or original test ROM/data; do not distribute commercial ROM images, proprietary firmware dumps, private keys, credentials or other protected third-party files.
- Keep all work isolated to this repository; no modifications to other projects or their protected baselines.
- Report verified source findings, third-party demonstrations, implemented code, actual tests, and unverified proposals separately.
- Provide exact source revisions, reproducible commands, logs and hashes, actual visual evidence where available (not mockups presented as hardware captures), known blockers and a bounded next-step testing proposal.
- Publish documentation and any offline diagnostic source to a dedicated dev/chr-r01 branch after checking repository conventions. Do not merge or promote releases.
- Strong priority: USB read-only X7 access and Bluetooth feasibility first; stable stock gameplay/recovery throughout. Do not skip safety gates for feature progress.

Return the CHR-R01 research/environment qualification, exact prerequisites, first read-only diagnostic design, Bluetooth resource/role findings, and the hardware test approvals needed for CHR-R02.

STOP — CHR-R01 qualification. No device writes.
