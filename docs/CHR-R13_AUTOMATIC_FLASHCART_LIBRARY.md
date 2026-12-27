# CHR-R13 — automatic flashcart library and two-firmware development

27 December 2026. Owner requested both Chromatic-side and Kaico-side design/build investigation. This is not permission to flash physical hardware. No target firmware image is supplied or installed. Baseline R12 5a0c72477563be1bc36e3b2760f0003023e5c397.

## Goal

Power off to insert/remove cartridges. On normal boot, observe stock cartridge presence and preserve native boot for ordinary, unsupported, ambiguous or absent cartridges. Recognised *qualified* flashcart profile may opt into a read-only catalogue, with a native-menu escape. Reuse existing code: R02 paired sector checks, R06 FAT32 reader, R11 Petit FatFs fixture proof, Magic Trick library UI/classification and bounded boot probe, Shiny Relay's authenticated transfer and known X7-specific driver. Never identify a physical cartridge from cosmetic title/logo or generic MBC type alone. No raw command probing, guessed addresses or calling CARTPROBE before reviewing maintenance side effects. ChroMagic and Magic Trick Enter can hold/reset the game core and are not passive; require idle and specific approval in a later hardware test. No real profile is enabled now.

## Tracks

A. Chromatic: retain stock normal gameplay, USB video, recovery, cartridge menu. Add safe detection only after verified profile; read-only sector interface, existing filesystem layer and native library UI. Use existing extension classifier; distinguish candidate filename from verified launch. Show GB/GBC and future SMS/NES categories, but stock GB/GBC FPGA cannot execute SMS/NES. Multi-core Magic Trick separate dependency and recovery gates; license check for SMS. No automatic firmware switching. Need actual nested folder/long-name catalogue, file read and hash, and native game launch testing.

B. Kaico: observed KY Technology CPLD/BIOS/OS=1, GBC, assembly 16.12.2016. Recover exactly matching owner OS files from independently read-only media path; compare vendor OS SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Not proof of exact matches; no exact source found. Existing R06–R10 BE/BF polling motifs unqualified; no guessed writes. Prefer exploring an SD-resident menu/protocol extension only if exact boot path and recovery verified; no CPLD/BIOS build or cross-flashing. Recoverability and backup require independent evidence. Later qualify restricted transport for read-only sector reads then file enumeration. Not equivalent to X7 or EZ-Flash Jr.

## Host model

[Code](../research/chr-r13/flashcart/library_gate.py) and [tests](../research/chr-r13/flashcart/test_library_gate.py) are deliberately fixture-only: fabricated identity, explicit session consent, generation and serial tickets, read-only FixtureMedia, reused exact R06 parser and R02 verifier. Unknown IDs fail closed and preserve native fallback; old tokens invalidated on removal/identity/gameplay, duplicate scans blocked, read failure atomic, no saved stale catalogue. Bounded 64-entry output, root-only FAT32 short aliases and fixture extensions (no claim of LFN, nested directories, complete metadata or bootable files). Auto-scheduling after qualification and consent not implemented; tests explicitly call begin. No USB, Bluetooth, serial, JTAG, real cartridge or file payload access.

[Local receipt](../evidence/CHR-R13_LIBRARY_HOST_LOCAL.txt): 11/11 unittest cases passed. Two synthetic volumes (MBR and superfloppy) each return PIXGB.GB, PIXGBC.GBC, PIXNES.NES, PIXSMS.SMS, excluding non-game/empty entries and save/directory; respectively 5 and 4 paired sector reads. All names and data synthetic, no actual Kaico records. This is an integration policy prototype, not operational hardware detection.

## Proposed first hardware diagnostic (not authorised to execute)

1. Record exact stock MCU v0.13.8 / FPGA v10.14 / FW v4.6 as user photographs (correlation between screens not established), and exact Kaico revision. Preserve original firmware and original media; use a verified non-writing acquisition path and an independent backup receipt. Read only the OS/firmware files needed, not user saves/ROMs. If no write-blocked or reliable read-only path available, stop.
2. Confirm exact vendor and owner OS hashes and review R06–R10 alongside any genuine exact-target source. Validate no mapper, SRAM, flash, SD, NVS, JTAG or firmware writes at this stage. A header probe that invokes maintenance mode is not passive; review separately.
3. When proven transport and safe test media exist, explicitly approve a separate diagnostic for bounded presence and one read-only sector pair, then read-only root listing/file digest. Reject identity mismatch, timeout, unstable reads, unknown medium. Check known original diagnostic file hash from R12; no existing save or ROM modifications.
4. Only after a passed read-only hardware qualification and separate written authorisation design writable transfer on spare media; verify authenticated sender/receiver, capacity, strict digest, cancellation, no overwrite/no live save change, valid format and rollback. SMS and NES require corresponding qualified core; they can be listed as files independently, never launch on stock GB core.

No physical writes, no custom firmware installation, no hardware access, no promotion. Retain future features from R01 (Bluetooth, BlueRetro, camera, IR, wireless printing, Google Drive, EverBoy etc.).
