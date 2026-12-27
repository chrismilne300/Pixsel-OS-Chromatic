# CHR-R16 — Kaico read-only catalogue and owner hardware boot confirmation
27 December 2026 | Parent CHR-R15A 79a4550f0d59f6555dbc46ce1830734347dc3738 | research only

## New physical owner evidence
Owner confirmed: "yes it booted on the Kaico/Chromatic" after being supplied the ordinary PXR15A.gb ROM (32768 bytes, reference SHA256 0d2b983efe6643e260c3fa916d2771ad1d17d71b27f22bda0607de8a9718d6ac). Treat this as owner-reported normal boot compatibility, not independent capture, exhaustive A/B/direction test or exact binary readback. Owner also returned Windows PowerShell Get-Volume output for D: FAT32, size 8037314560 bytes (8.037 GB decimal, 7.485 GiB binary of reported volume, not separately measured card capacity). The following recursive PXR15A.gb hash query returned no rows; no exact device-copy digest established. No assumption about filename, position, or whether PXR15A still present on D:. Card is owner-reported as Kaico media. Original Kaico menu/firmware and existing save files remain protected.
This reduces the target filesystem to FAT32 and supplies the first owner-reported successful ordinary application boot. No physical cartridge-register, SD protocol or filesystem transfer was performed by the research team. User reports do not qualify the storage transport.

## Three parallel workstreams and fresh evidence
1. [Kaico static storage-path analysis](CHR-R16_KAICO_SD_PROTOCOL.md). Exact owner archive SHA matches R14. Entry walk 19057 starts, zero conflicts: static semantic evidence correlates BE00 with SD SPI byte transfers, BF00/BF80 shared mode/control; ordinary-buffer receive uses SD multi-block read/stop roles, data-token wait and 512-byte receive. Ordinary-buffer root 416 reachable instructions, zero conflicts; init 940; alternate target transfer, write and flash-related paths separately identified and forbidden. Both intended read and init reach mutable ROM-space control state 0213. Stock game launch relocates a routine into WRAM before restoring cartridge mapping and jumping into ordinary game entry. Neither register reachability nor read-side effects in game mapping are qualified. Status/data reads must not be treated as passive probes. No vendor code executed, redistributed or patched; no guessed register sequence.
2. [Recovered prior drivers](CHR-R16_DRIVER_RECOVERY.md). TXTReaderGB b473b93aa8e83988a23dc35e83aa2093d51cf00b, VGM_player d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff; 10/10 normalized source pairs matched. X-series implementation not interchangeable with older Kaico. New GB Extreme menu redevelopment evidence targets different cart/rights, not a reusable Kaico ordinary-ROM backend. No independently supported exact Classic Kaico transport located.
3. [Filesystem host test](../research/chr-r16/fs/README.md). Exact R11 Petit FatFs R0.03a parser retained; a config flag enables FAT16 in addition to FAT32. Original R02 20/20 and R06 15/15 passed. Four genuine local ASan/UBSan test cases: FAT16 and FAT32, MBR and superfloppy; each listed six synthetic .GB/.GBC candidate files across root/nested/fragmented directories. 73/77/74/78 partial-read callbacks; no pf_write or disk_writep symbols; four pair drift, four FAT mirror mismatches, four late read faults and a cyclic directory rejected; atomic discard of partial results. Repeat log byte-identical. These are synthetic metadata, not physical reads, not actual owner filenames, not ROM content/launch validation, no long filename or exFAT. Native port requires compact per-directory paging because host double-buffer catalogue occupies 8712 bytes before other Game Boy state, exceeds DMG WRAM; do not transplant directly.

## Preserved fail-closed gate
Fresh R13 exact source (library_gate.py blob 2a8e136dcac6ff9cf695c6f8cc4fbb95e1c9d93d, test_library_gate.py blob cb722af4dd53de5085af026302f6a8e3bfc71670) 11/11 passed. R16 new hardware gate tests 2/2 passed: archive/OS digest or cosmetic identity and guessed register motif cannot qualify physical card; old fixture catalogue and tickets invalidated at unknown profile. No physical scan called. Reproduce from research/chr-r16/gate:
```sh
mkdir -p prior
ref=79a4550f0d59f6555dbc46ce1830734347dc3738
for f in library_gate.py test_library_gate.py; do git show "$ref:research/chr-r13/flashcart/$f" > "prior/$f"; done
for f in chr_r02_sector_model.py chr_r06_fat32_model.py; do git show "$ref:diagnostics/$f" > "prior/$f"; done
(cd prior && python test_library_gate.py)
python test_r16_hardware_gate.py
```

## Next gate — practical sequence
- Preserve R15A as normal cartridge test. Verify known file exists on Windows card and exact reference hash where possible; request a picture and A/B/D-pad observations if not already tested. No change to card contents needed for this verification.
- Focus FAT32 on existing source; native port: bounded compact one-directory/page staging, repeated read integrity, safe geometry, FAT-chain/mirror validation, explicit unknown/timeout state; test target memory and actual GB emulator. No fake file listing in an owner-facing ROM.
- Critical path: independently document exact Kaico CPLD/BIOS and post-game-launch mapping/access semantics from vendor documentation or qualified passive trace of stock operations, without soldering; no blind probes, flashcart mapper toggles, original-series OS or GBOS override. Until that evidence, no deployable sector command driver or new physical storage build.
- Once nonpersistent control and restoration are established and explicitly approved: test on spare/verified backup card, bounded read of one paired known sector and compare independent PC reference; then read-only FAT32 directory metadata against reference, verify exact match/no existing file changes and normal stock menu. Keep SD write disabled, no live saves. Wireless still separate qualified transport (R14) after read-only storage proof.

No physical writes, no new ROM claiming SD access, no firmware replacement. No master merge. All R01 future scopes retained.
