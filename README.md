# Pixsel-OS-Chromatic

**Pixsel OS — Chromatic Edition** — private Pixsel Studios research and development for the 2025 ModRetro Chromatic.

A proposed lightweight native system service layer for retro connectivity, taking advantage of the Chromatic's ESP32, FPGA, USB-C, GBC infrared and link interfaces. Focus on original, safe, local-first tools and preserve standard gameplay and cartridge compatibility.

## Current checkpoint: CHR-R01 (27 December 2026)

- [Research baseline, evidence, upstream sources and qualification plan](docs/CHR-R01_RESEARCH_BASELINE.md)
- [Development department startup prompt](docs/CHR-R01_START_PROMPT.md)

**No custom firmware implemented or tested yet.** The above files capture research, third-party demonstrations and proposed engineering, not tested Pixsel functionality. The original firmware, EverDrive cart/SD and other project baselines remain protected.

## Priorities

1. Qualify official source/build/recovery and exact hardware revisions.
2. Prove safe **read-only** USB access to EverDrive GB X7 SD, and investigate native Bluetooth pairing with stock BlueRetro.
3. Later, with separate hardware approval, qualify write support on a disposable SD and local Wi-Fi transfers.
4. Recover Pocket Milo/Pixsel Link photo and IR research; explore original Game Boy Camera extraction, gallery, printing and wireless controllers.
5. Investigate optional phone-mediated Google Drive backup, EverBoy virtual-link connectivity, cross-device companion functions and a native original retro-style interface.

No soldering or device writes during initial research; no live save changes, firmware flashing, master merges, cloud credentials or copied commercial ROMs. Work in bounded research branches and return reproducible evidence before requesting hardware tests.
