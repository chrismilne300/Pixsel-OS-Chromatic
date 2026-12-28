# Pixsel-OS-Chromatic

**Pixsel OS — Chromatic Edition** — private Pixsel Studios research and development for the 2025 ModRetro Chromatic.

A proposed lightweight native system service layer for retro connectivity, taking advantage of the Chromatic's ESP32, FPGA, USB-C, GBC infrared and link interfaces. Focus on original, safe, local-first tools and preserve standard gameplay and cartridge compatibility.

## Research checkpoint: CHR-R19 (28 December 2026)

- Owner confirms R17P power-cycle returns to normal Kaico menu. This is ordinary-ROM recovery evidence, not arbitrary replacement-menu recovery.
- [Exact GBOS loader discovery](docs/CHR-R19_LOADER_CONTRACT.md): archived firmware contains explicit SD path, 32 KiB staging, 32,234-byte overlay from 0216, re-entry at 08E5 rather than 0100. Exact reproducible static receipt and synthetic overlay model passed 3 positive groups + 13 rejection tests; physical staging and recovery not qualified. [Source and receipts](research/chr-r19/loader/).
- [Interactive Pocket Milo-based native catalogue](research/chr-r19/menu/README.md): compiled 32 KiB fixture/blocked ROMs, 56 fixture and 16 blocked assertions each in SameBoy DMG/CGB, zero cart/serial CPU writes. Live SD remains blocked; fixture only and ordinary ROM, never GBOS.
- [Paired read-only provider](research/chr-r19/paired/README.md): 1,076 host assertions against synthetic FAT32 regular-file images with two independent sector reads, sticky errors, metadata allowlist, identity and bounds. Non-test native object compiles, live attachment disabled; no physical provider.
- [Paired native fixture integration](research/chr-r19/menu/paired/): PXR19P links the exact paired provider and unchanged native browser; 56 assertions each on DMG and CGB, zero cart/serial writes, 14/14 screenshots and UI states identical to fixture browser. Only synthetic metadata; 1,679 B static DATA + 2 B initialized (future real provider and stack unqualified).
- No GBOS install, physical SD commands or firmware changes. Next gate: establish actual menu-overlay physical memory semantics and safe recovery, then qualify a hardware-backed metadata-only sector read.

## Earlier checkpoint: CHR-R18 (28 December 2026)

- [Owner physical R17P receipt](docs/CHR-R18_R17P_PHYSICAL_RECEIPT.md): R17P boots on Kaico/Chromatic. First 16 WRAM bytes CRC32 `3DE6E51B` matches archive's terminal loader prefix; full CRC32 `597D9828` differs from `EE9F73DB`. Corroborative partial fingerprint only, not revision identity or live SD access. No new firmware or device commands.

- [Offline residue analysis](docs/CHR-R18_RESIDUE_ANALYSIS.md): exhaustive single-byte substitutions produce exactly one candidate at C014; other CRC collisions possible. No actual byte read or SD mode inferred. [Reproducer and receipt](research/chr-r18/residue/).
- [Stock USB re-audit](docs/CHR-R18_STOCK_USB_REAUDIT.md): official MCU and FPGA pinned; no supported direct Kaico cart/SD command found. No COM/JTAG probes or firmware loads.

## Earlier checkpoint: CHR-R17 (27 December 2026)

- [Kaico launch residue preflight](docs/CHR-R17P_KAICO_BOOT_PREFLIGHT.md): original Pocket Milo-derived 32 KiB ROM PXR17P.gb, SHA-256 dd12819789e52cca93a28b84809e64c35c6e4c1c05daef3f9d0f0230c2580674. Six SameBoy tests passed, zero CPU cartridge/serial/snapshot-region writes. Hardware observation requested; this is **not live SD access**. [Rebuild](research/chr-r17/preflight/README.md).
- [Native catalogue fixture](research/chr-r17/native/README.md): GBDK 4.4.0, reused exact Petit FatFs and R16 metadata fixtures, compact one-directory paged FAT32 GB/GBC aliases. Host sanitizer tests and native SameBoy DMG/CGB tests, 56 assertions each. Zero cartridge/serial CPU writes in exercised native fixture tests; no hardware provider implemented. [Receipt](research/chr-r17/native/sameboy-receipt.json).
- [Live read acceptance gates](docs/CHR-R17_LIVE_READ_ACCEPTANCE.md) and [alternative route research](docs/CHR-R17_ALTERNATIVE_LIVE_CATALOGUE.md). Exact post-launch SD register availability and safe entry/exit remain unknown. No firmware replacement, SD protocol/register probes or physical writes performed by the research environment; ordinary stock launch may involve independent cartridge housekeeping.

## Earlier checkpoint: CHR-R16 (27 December 2026)

- [Read-only Kaico catalogue research and owner hardware boot receipt](docs/CHR-R16_READONLY_KAICO_CATALOGUE.md). Owner reports R15A boots on Kaico/Chromatic; Windows reports FAT32 volume 8037314560 bytes; exact on-card ROM digest unavailable.
- [Kaico static path](docs/CHR-R16_KAICO_SD_PROTOCOL.md): SD SPI receive and game handoff identified in exact vendor archive; post-handoff register availability, safe entry/exit and exact physical ABI unqualified. No deployment.
- [Recovered drivers](docs/CHR-R16_DRIVER_RECOVERY.md) and [nested FAT fixture tests](research/chr-r16/fs/README.md): four layouts passed, no write symbols; fail-closed policy regression passed. Real Kaico SD access not demonstrated. No firmware, device-command or save changes.

## Earlier checkpoint: CHR-R15A (27 December 2026)

- [Pocket Milo-based native cartridge menu prototype and tests](docs/CHR-R15_POCKET_MILO_UI_TEST.md).
- Original 32 KiB mapper-0 monochrome GB ROM: recovered UI07Y font, frame and cursor, existing A21 primitives; five interactive status pages. SameBoy DMG and CGB compatibility tests: 76 assertions each, zero CPU cartridge/serial writes on exercised paths; actual Kaico boot and storage/transport not yet tested.
- [Source and build instructions](research/chr-r15/integration/INTEGRATION.md), [QA reproduction](research/chr-r15/qa/README.md), [Milo provenance](research/chr-r15/milo/MILO_REUSE_PROVENANCE.md). Ordinary game only; never install as GBOS. No device writes or firmware update from this research environment.

## Earlier checkpoint: CHR-R14 (27 December 2026)

- [Stock-first Kaico Flashmaster qualification](docs/CHR-R14_STOCK_FIRST_FLASHMASTER.md)
- Owner archive matches vendor reference, static boot-name audit and fresh unchanged A21 SameBoy tests pass. Exact cartridge OS-loader contract, SD transport and stock native Bluetooth file receiver remain unqualified.
- [Reproduction and actual emulator receipts](research/chr-r14/diag/README.md). Ordinary original ROM only; no physical writes, firmware override, or direct wireless transfer performed. Separate approval required for any physical test.

## Earlier checkpoint: CHR-R13 (27 December 2026)

- [Automatic flashcart library and both firmware tracks](docs/CHR-R13_AUTOMATIC_FLASHCART_LIBRARY.md)
- Eleven host-only integration policy tests pass. Real Kaico detection and microSD transport are unqualified; no hardware firmware image or flashing.
- Recover and reuse existing Pixsel filesystem, Shiny Relay and Magic Trick components. Native gameplay and stock recovery remain protected.

## Earlier checkpoint: CHR-R12 (27 December 2026)

- [CHR-R12 wireless ROM transfer and community FPGA reuse](docs/CHR-R12_WIRELESS_ROM_AND_MAGIC_TRICK_CHECKPOINT.md)
- Shiny Relay exact sender: original GB diagnostic and synthetic bytes passed TLS **loopback**, no physical hardware.
- Magic Trick NES/SMS community FPGA and Wi-Fi Files: source and host qualification; no firmware deployment. Flashcart compatibility is destination-specific.

## Earlier checkpoint: CHR-R11

- [CHR-R11 reuse, picture renderer and Shiny Relay checkpoint](docs/CHR-R11_REUSE_AND_PICTURE_CHECKPOINT.md)
- **Pixel 7 → Chromatic Bluetooth picture:** existing Android sender + bounded receiver + actual stock LVGL host raster qualified; no physical Bluetooth or custom firmware activated.
- **EverDrive X7:** public Shiny Relay fork includes experimental USB SD bridge and upstream-reported physical result. Qualify existing bridge, not a duplicate. Kaico remains separate/unproven.

## Earlier checkpoints: CHR-R10 and before

- [CHR-R10 parallel qualification and R11 handover](docs/CHR-R10_PARALLEL_QUALIFICATION.md)

- [CHR-R09 parallel qualification and R10 handover](docs/CHR-R09_PARALLEL_QUALIFICATION.md)
- [CHR-R08 atomic snapshot and memory qualification](docs/CHR-R08_ATOMIC_SNAPSHOT_AND_MEMORY_QUALIFICATION.md)

### Original research baseline

- [Research baseline, evidence, upstream sources and qualification plan](docs/CHR-R01_RESEARCH_BASELINE.md)
- [Development department startup prompt](docs/CHR-R01_START_PROMPT.md)

**Offline source builds, research RTL, host diagnostics and CI tests only.** The reports distinguish measured offline results from unqualified hardware behavior. No custom firmware or mapper commands have been run on Chris's console, no pairing or live save changes. Original firmware recovery, EverDrive cart/SD and other project baselines remain protected. This development branch is not a release.

## Priorities

1. Qualify official source/build/recovery and exact hardware revisions.
2. Prove safe **read-only** USB access to EverDrive GB X7 SD, and investigate native Bluetooth pairing with stock BlueRetro.
3. Later, with separate hardware approval, qualify write support on a disposable SD and local Wi-Fi transfers.
4. Recover Pocket Milo/Pixsel Link photo and IR research; explore original Game Boy Camera extraction, gallery, printing and wireless controllers.
5. Investigate optional phone-mediated Google Drive backup, EverBoy virtual-link connectivity, cross-device companion functions and a native original retro-style interface.

No soldering or device writes during initial research; no live save changes, firmware flashing, master merges, cloud credentials or copied commercial ROMs. Work in bounded research branches and return reproducible evidence before requesting hardware tests.
