# CHR-R17 — actual live directory read acceptance contract

Parent CHR-R16 682e0b8dd2bcf31d2f2ba59c4c831b1ac6f1ca1d. Owner confirmed ordinary R15A boot. Windows D: FAT32, reported volume 8037314560 bytes; exact on-card ROM checksum absent. Goal actual live Kaico microSD listing on stock Chromatic; fixture or stale Windows snapshot is not a live success. No firmware flashing, soldering, physical device commands or live save writes from this environment.

## Required items in order
1. Exact owner cartridge and game-launch state: evidence of expected loader path using a non-invasive ordinary ROM and internal-memory-only observation. Match is corroborative, mismatch inconclusive; not a hardware decode proof. Do not read or write BE/BF or X-series BD register windows in this test. Do not distribute vendor ROM bytes.
2. Physical interface: independently verify accessible peripheral and exact safe control mode of owner CPLD/BIOS while executing ordinary ROM. Document pre/post mode, read-side effects, any transient command writes, bounds, timeouts, nonpersistent state, cancellation and restoration. A hash match alone cannot satisfy this. R16 root analysis identifies shared flash-related control paths and mutable ROM-space shadow; no guessed register sequence, no third-party firmware substitute. Obtain vendor-supported documentation or qualified passive hardware trace without soldering; do not use active Cart Clinic maintenance mode as a passive probe.
3. Portable/native parser and UI: existing Petit FatFs source pin, FAT32, compact paged catalogue, actual compiler/memory proof, actual emulator test of synthetic metadata with strict read-only provider. Fixture evidence is not media evidence. No file payload or save inspection for a catalogue; no long filename claim unless decoded; no launch of listed files.
4. Only following exact verified hardware semantics and separate owner approval of transient nonpersistent controls on disposable/verified backed-up card: bounded paired metadata sector read, compare with independent host baseline respecting media identity. No SD writes, flash mode, mapper changes of unknown effects or save operations. Confirm original stock menu/gameplay after session. Then qualify mounted FAT32 directory metadata, 8.3 aliases and pagination; compare actual live list to independent Windows inventory. Abort on unexpected change, timeout or failure. No output on errors presented as empty card.
5. Only after live catalogue/sector read passes and separate approval of storage writes: investigate a new isolated file on spare SD, readback/hash, compare existing files and filesystem; later transport from phone. Wireless is a separate stock transport problem, not implied by filesystem access.

## Evidence grades
- Owner-reported boot is physical compatibility evidence, not cart SD access.
- Native fixture ROM must not claim actual SD read. If distributed, clearly name test fixture or preflight and never GBOS.GB.
- Windows inventory build (if separately requested) must label source as a PC snapshot, not live access. Never make it the successful live criterion.
- Distinct risks: cart stock loader may program game storage/flush cached saves on launch independently of original ROM bus writes. Back up card and use ordinary ROM on spare or approved backed-up card. No SD writes initiated by disallowed backend.

Keep R15A immutable and native game compatibility protected.
