# CHR-R11 — Recover existing Game Boy flashcart filesystem reader

27 December 2026. **Source recovery and fixture-only host qualification.** No physical command, cartridge register access, firmware or save change, live media access, ROM execution, or USB/serial opening. Existing Windows enumeration and owner photographs remain the physical baseline; no new physical success claimed.

## Recovered, exact and licensed

| Project | Exact revision | Licence / upstream scope |
|---|---|---|
| [RodrigoCard/TXTReaderGB](https://github.com/RodrigoCard/TXTReaderGB/tree/b473b93aa8e83988a23dc35e83aa2093d51cf00b) | b473b93aa8e83988a23dc35e83aa2093d51cf00b | MIT Rodrigo 2025 and Toxa 2024 notices, LICENSE blob 0570f8ba54384ba8ac0bd798c4f65a9c5c50f238 |
| [untoxa/VGM_player](https://github.com/untoxa/VGM_player/tree/d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff) | d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff (same pin as R07) | MIT Toxa 2024, LICENSE blob 7f784f74cc5445bf2329acbffe36701c7fafc9e4 |
| Petit FatFs R0.03a inside both | Git blobs below, same LF-normalized implementation | ChaN 2019 open redistribution with retained notice; no warranty. Retain this separate notice **and** applicable project MIT notices if vendoring code. |

43 selected upstream **source-text blobs**, including each LICENSE, file browser, target build, filesystem, driver, and read functions, were fetched by exact commit and SHA-1 Git blob-verified. All source identities and sizes appear in the [local test receipt](../evidence/CHR-R11_PFF_HOST_LOCAL.txt). The original text has not been vendored here; host workflow fetches only those pinned selected sources, compiles just Petit FatFs, and destroys tempdir. No copyrighted game, audio asset, firmware image or prebuilt ROM fetched, built or executed in this workstream.

| Functionality | TXTReaderGB blob | VGM_player blob |
|---|---|---|
| src/pff.c | c581a5bdeee88d790c5b26ec79ac6b88b3dc39f5 | fbe6c3791db90730ae21e52cecaf73a72df16f46 |
| include/pff.h | 78e9e50cc34730cf13a52c9f6503fae042fb7709 | fc64eb9106a01850ee51539d30e4bd6227e5edd0 |
| include/pffconf.h | 2146c201173afe7cba8cb82a4ac3193419e6daca | 569138896fe87d929eb4f8d35f8ec1be201f69f6 |
| include/diskio.h | a1430d17b7ce0d158a9b8b205c633b4d823e4825 | 9590c98847d599a8d5b52fce0dfa9331c119a895 |
| src/gb/everdrivex/diskio.c | 66f6cf8b989c805ce62aa7c29230258c4d42e884 | 9bebdc173c953fc6964418a775b402cb0c93ed52 |
| src/gb/everdrivex/spi.c | c4c1b910e6a1cf5c981ec38586e4d206570a088d | 5c6afd97e889bb8e78e28c69488590604b2074fc |
| include/gb/everdrivex/everdrivex.h | 9dbf2e5e04a358b5eb39a85fdd223a4603b1f5e0 | f61b23a7b3b569237e3ef3588d74bbd32ceb32f4 |
| include/gb/everdrivex/spi.h | f9ac5dda32e99d7fee1a72701ab81ee94199e30b | f9ecaf7f8a47c35603886fdaa453783d888cee7e |
| src/gb/ezflashjr/diskio.c | 27496c695604535811ab7da30cdb4f964559f30d | 2af7712e81d4fdc62f73027223ed7bcf1950cc1d |
| include/gb/ezflashjr/ezflashjr.h | e3c76e2b8ef1bc529ae9423b296292cf79c9fc3d | fbc7d64a4ecc227cd3a4a98aa97e8564e9c766be |

**Every one of these 10 paths is exactly identical after newline normalization** (CRLF versus LF). Source SHA-256 of normalized pff.c is 5e2803da920e6f57283a6b0db9f40a3dfaae0344adee16038bc3ec0bd82adace; normalized X driver diskio.c d13695ff34bd1a8d4055d6a071951137f55e22d71466bf972928ca2f7a854d0c. This is reuse of R07's driver, not a second independently implemented or qualified cartridge driver.

## What exists already

- TXTReaderGB real build targets separately select EverDrive-X or EZ-Flash Jr. src/filebrowser.c blob 2335282c00cda6a42e17ceeb91fde33cf07054cb, lines 211–255, calls pf_mount, pf_opendir, pf_readdir, presents names/lengths, filters TXT/MD/CFG/INI and allows all extensions. Preserve the actual disk-backed build; SD_READ_EMULATION and TXT_READ_EMULATION are mock modes, not physical evidence.
- src/txt_player.c blob ba1e6b873eda3f43d01db0220959f21988cf3a00 lines 164–187, 205–231 and 265–300; include/txt_player.h blob 037c6d404858bd52ff1a4cb7a279b582d16c3651 line 18. Reads 64 bytes at a time into a real byte buffer, opening a chosen file and seeking byte offsets before parsing text. This qualifies **source-level existence of arbitrary byte reads to RAM**, not a PNG decoder, image viewer or USB bridge.
- VGM_player's GB read path src/gb/vgm_player.c blob fa2cc49c88705759c749d5036f44433a821bcdaf lines 131–156 and 191–195 demonstrates opening data files, seeking, streaming 64-byte chunks into a 2,048-byte readahead buffer. Reuse file I/O only; no music played, copied or generated.
- Read, seek and directory APIs enabled; write API disabled, FAT32 only. Petit FatFs is an 8.3-name parser, not an exFAT or LFN implementation. Single active file cursor; serialize access. disk_readp is the key board-specific boundary (partial bytes in a sector), disk_initialize is the board-specific initialization boundary.
- Upstream UI needs robust error handling: browser can present mount/directory failure as empty directory, mount status assignment appears inverted in its success flag, seeks in the TXT viewer are not uniformly checked. Source-review observations, not confirmed causes of reported physical failures.

## Physical reports and the Kaico split

1. [Author release page](https://rodrigocard.itch.io/text-reader-gb) credits bbbbbr with EverDrive-X7 success and states EZ-Flash Jr tested. README initially labels X3/X5/X7 untested, then credits X7 success. Exact successful hardware revision, OS version and test log unavailable; do not generalize to all X7s, X5 or X3. [Public alpha](https://rodrigocard.itch.io/text-reader-gb/devlog/1019008/first-public-alpha-release) records a clone owner's failure; pinned README says two older clones failed author tests.
2. [October 16, 2025 user report](https://itch.io/t/5428194/how-to-you-add-your-txt-files-exactly): reported official X7 Model 17 Rev C (20 February 2018), FW 1.06 failed to list files both in TXTReaderGB and VGM_player. Author confirms SD directory/file support was intended. Third-party anecdotal evidence in both directions, not laboratory qualification. Demo success does not establish disk access. Do not recommend firmware update as a diagnostic.
3. VGM's [source README](https://github.com/untoxa/VGM_player/blob/d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff/README.md) lists X3/X5/X7, EZ-Flash Jr and old Game Gear cart targets. Treat as target declaration, not verified physical compatibility. Existing file primitives depend on cartridge hardware access, not host USB serial.
4. Owner's Kaico Flashmaster Pro system info shows KY Technology firmware, CPLD/BIOS/OS 1, GBC, ASM date 16 December 2016. R06–R10 vendor archive OS SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae was examined offline only; exact owner binary equivalence unknown. R09–R10 found BE/BF-window access motifs, **not a proven mapper or SD register map**; known X7-reference addresses not resolved, with thousands of unresolved pair access directions. Thus shared filesystem layer is useful, but the X driver is not a proven Kaico driver. Neither target's physical SD command is qualified here.

Other prior art (scope checked, no unrelated binaries fetched):

| Project/revision | Reuse judgement |
|---|---|
| [daid/ezflashjr](https://github.com/daid/ezflashjr/tree/1fb0b1867256ddf4bb0de533ccbc1cf567737ad3) | EZFlash Jr research documentation archive also lists vendor firmware and dumps; no licence verified. No firmware/dumps retrieved here; reference only and different hardware. |
| [konsumer/dkart](https://github.com/konsumer/dkart/tree/d991415de5d58a4ea41ccaf018016df5092277f0) | MIT (LICENSE blob 1d89d49345a3e189ba3e1bc1677900faf134b07d). Custom ESP32/SD cart hardware/design, README requires soldering and describes incomplete PCB. Not an unmodified Kaico/X7 adapter. |
| [afska/gba-flashcartio](https://github.com/afska/gba-flashcartio/tree/e236433adc429a83896c57f53bb61b5d720a3357) | MIT (LICENSE blob 8d68eb5c57e2e31b632a9ac34efc8f302239ffe0). Read-only FatFs reference for GBA X5/Mini/EZ Omega-specific hardware; reports ROM banking and autosave hazards. GBA DMA/ARM memory path is **not** GB/GBC X7 or Kaico implementation. |

## Local measured fixture qualification

The [local receipt](../evidence/CHR-R11_PFF_HOST_LOCAL.txt) is Python 3.12.16 + GCC 14.2.0. Unchanged upstream pff.c and headers compile with ASan and UBSan; single host-only BANKED macro shim, ignoring SDCC pragmas, no upstream source modifications. LeakSanitizer disabled because executor ptrace constraints prevent it running; ASan/UBSan fail on errors. No hardware code compiled, no external device/media opened. A disk_readp test double reads only bounded embedded synthetic sectors, 512-call cap; no disk_writep implementation, and nm confirms neither it nor pf_write linked.

Reuse R09's existing R02/R06-backed synthetic FAT32 fixture, original text and fragmented chain 3→7→5. Both volumes verified by existing R09 checker first; add standard FAT32 identification string at BPB offset 82 so upstream Petit FatFs mounts. Second fixture changes the short name to PIXSEL.BIN and data to 1,103 deterministic original non-ROM bytes spanning all byte values, including zero. It is not a picture format. This demonstrates binary-file access rather than text parsing, not image decode.

| Upstream | Fixture | Size (exact compared bytes) | Directory entries | Normal read callbacks | Injected fault |
|---|---|---:|---:|---:|---|
| TXTReaderGB | MBR, PIXSEL.TXT | 1,103 | 2 | 37 | FR_DISK_ERR, 2 partial bytes, file closes |
| TXTReaderGB | Superfloppy, PIXSEL.BIN | 1,103 | 2 | 34 | same |
| VGM_player | MBR, PIXSEL.TXT | 1,103 | 2 | 37 | same |
| VGM_player | Superfloppy, PIXSEL.BIN | 1,103 | 2 | 34 | same |

Each test lists two root entries, checks a unique file alias/size, rejects missing name, compares all bytes in 64-byte reads across fragmented sectors, verifies EOF and a seek/read spanning a cluster, confirms out-of-range seek clamps to EOF, and injects failed read of next cluster. Partial data can be returned in output buffer despite error; caller **must discard it**. All four tests pass. Expected fixture SHA-256 text a2b9f0ec7402afcbe19ecc5728f692137c91d79e22c13e324c2941e8e18e2e29, binary ec2d61c5e88ac2be4d07905b561e57725bd0d9c98c9b373fb6ff9c84e879db96; digest of generated expected bytes plus C exact comparison, not hardware checksum. These successful tests qualify reused filesystem **only on host fixtures**. No emulated cart, GBDK build, real SD timing, hardware recovery or on-console screenshot.

## Integration decision — reuse, not duplicate

1. Existing R02/R06/R09 validation remains the safety gate; Petit FatFs assumes a well-formed FAT volume and does not fully validate geometry, compare FAT mirrors, detect every cluster cycle/cross-link, bound mount trust or reject clipped seek itself. Use hardened checks and fixed diagnostic alias/size plus read budget before exposing data. For production, account for validated seek bounds, exact count, serialized single cursor, stable media identity and stale cache rejection.
2. Adapt existing pf_mount/pf_opendir/pf_readdir/pf_open/pf_lseek/pf_read for UI rather than write another FAT implementation. Use binary read API, not text rendering for pictures. Future image decoding is separate behind validated length/type/digest; no picture extraction demonstrated by this test. Small synthetic original image payload can later be rendered only when its own parser and pixel-content test are qualified.
3. Board-specific X7/EZFlash Jr driver reviewed but **not executed**: SPI busy poll in spi.c has no timeout, CachedSector in diskio.c can be assigned before data-token success and CRC bytes are discarded. It also uses byte-vs-block address conversion before setting the cache locator. A future qualified adapter must bound wait, invalidate cache on any error, maintain canonical LBA, verify full data integrity, enforce capacity/offset/count and restore access state. FAT write disabled does not forbid mapper control writes and SD initialization/control operations. No raw hardware access from generic UI.
4. Separate profile for each cartridge. X7 work can build on existing driver after exact revision and transport qualification; don't copy register sequences to Kaico. Require owner-matched part/OS evidence, validated identity, proof of allowed read transport, backup/recovery procedure, a disposable card and separately authorized first control operation (would be physical writes). Until then, host filesystem is reusable, cartridge transport is unqualified.
5. Keep external-PC USB protocol/Chromatic MCU/FPGA and cartridge SD interfaces separate. A cartridge-resident reader doesn't automatically expose SD card over USB, Bluetooth, BlueRetro, Google Drive or the native kernel; all remain distinct integration workstreams.

## Reproduce

From repository root:

```bash
python3 tools/chr_r11_pff_reuse.py
```

Requires Linux host, Python 3, gcc, nm, curl, network for pinned source text; no devices. Workflow .github/workflows/chr-r11-pff-reuse.yml verifies exact inherited R02, R06, R09 fixture hashes, fetches/pins upstream text and performs identical host test; no checkout credentials retained or device attached. No third-party source vendored, no firmware or executable artifact published. Do not run existing cartridge ROMs against live media under current stop-before-physical-writes gate.

## Hosted reproduction — PASS

Source commit bc553866529da222dce471b7bee901207c284f8f, [GitHub Actions run 52150587781 job 161260342635](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52150587781/job/161260342635) completed successfully, Python 3.12.3/GCC 13.3.0. [Timestamped hosted excerpts](../evidence/CHR-R11_PFF_HOST_CI.txt) reproduce all **62 aggregate marker lines exactly and in order** (43 blob identities, 10 normalized identities, 2 fixture summaries, 2 write-symbol checks, 4 successful fixture tests and one final pass marker). All three inherited fixture-source SHA-256 gates passed. CI builds/runs only host test harness; no physical evidence upgraded.
