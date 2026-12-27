# CHR-R16 — Recovered flashcart SD driver and compatibility gates

27 December 2026. Research only. No device access, no cartridge/SD transactions, no unlock, no flash/save write, no executable cart firmware or third-party firmware retrieved/executed. User-owned Kaico vendor archive analysis is the separate protocol workstream. **Do not run an X7, EZ-Flash Jr or old GG mapper driver on the Kaico.**

## Reuse inventory and new verification

The authoritative previous recovery is [CHR-R11 filesystem reuse](https://github.com/chrismilne300/Pixsel-OS-Chromatic/blob/79a4550f0d59f6555dbc46ce1830734347dc3738/docs/CHR-R11_FLASHCART_FILESYSTEM_REUSE.md), and [R12 Kaico split](https://github.com/chrismilne300/Pixsel-OS-Chromatic/blob/79a4550f0d59f6555dbc46ce1830734347dc3738/docs/CHR-R12_WIFI_KAICO_REUSE.md). R11's source recovery commit bc553866529da222dce471b7bee901207c284f8f had independent local and hosted results, run [52150587781](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52150587781/job/161260342635). R11 ran the unchanged Petit FatFs parser (C on host), 4 cases with synthetic MBR/superfloppy fragmented original payloads, ASan+UBSan, no write routines linked. It did not execute either actual cart driver. The two projects below are not independent implementations.

- [RodrigoCard/TXTReaderGB@b473b93aa8e83988a23dc35e83aa2093d51cf00b](https://github.com/RodrigoCard/TXTReaderGB/tree/b473b93aa8e83988a23dc35e83aa2093d51cf00b), MIT, LICENSE blob 0570f8ba54384ba8ac0bd798c4f65a9c5c50f238. Pinned README blob 9012e5f7aed4a0e8fce6b40afbe803ca70cc94db reports old clones failed, X7 success from another tester, EZ-Flash Jr author test. Clone compatibility unconfirmed.
- [untoxa/VGM_player@d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff](https://github.com/untoxa/VGM_player/tree/d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff), MIT (LICENSE blob 7f784f74cc5445bf2329acbffe36701c7fafc9e4). README blob 7f99ba6ff4986eb5e6679991b4dcf170ec71848f targets **old EverDrive Game Gear**, **GB X3/X5/X7**, and **GB EZ-Flash Jr**. Game Gear is a different bus/platform. No audio/code from songs or game payloads accessed.
- Petit FatFs R0.03a is ChaN 2019 open source with retained source notice and disclaimer; both project MIT notices and the separate FatFs notice apply if vendoring. Keep upstream credit, retain exact pins.

Fresh in R16: fetched selected source text via GitHub at both exact revisions and compared recovered content after CRLF→LF normalization: **10/10 matches**, same Git blob identities reported in R11. See source-receipt.json. This is a source recovery/equality test, not a new host filesystem or hardware test. The concurrent filesystem specialist handles the new listing proof.

| Exact source path | TXTReaderGB blob | VGM_player blob |
|---|---|---|
| src/pff.c | c581a5bdeee88d790c5b26ec79ac6b88b3dc39f5 | fbe6c3791db90730ae21e52cecaf73a72df16f46 |
| include/pff.h | 78e9e50cc34730cf13a52c9f6503fae042fb7709 | fc64eb9106a01850ee51539d30e4bd6227e5edd0 |
| include/pffconf.h | 2146c201173afe7cba8cb82a4ac3193419e6daca | 569138896fe87d929eb4f8d35f8ec1be201f69f6 |
| include/diskio.h | a1430d17b7ce0d158a9b8b205c633b4d823e4825 | 9590c98847d599a8d5b52fce0dfa9331c119a895 |
| src/gb/everdrivex/diskio.c | 66f6cf8b989c805ce62aa7c29230258c4d42e884 | 9bebdc173c953fc6964418a775b402cb0c93ed52 |
| src/gb/everdrivex/spi.c | c4c1b910e6a1cf5c981ec38586e4d206570a088d | 5c6afd97e889bb8e78e28c69488590604b2074fc |
| include/gb/everdrivex/spi.h | f9ac5dda32e99d7fee1a72701ab81ee94199e30b | f9ecaf7f8a47c35603886fdaa453783d888cee7e |
| include/gb/everdrivex/everdrivex.h | 9dbf2e5e04a358b5eb39a85fdd223a4603b1f5e0 | f61b23a7b3b569237e3ef3588d74bbd32ceb32f4 |
| src/gb/ezflashjr/diskio.c | 27496c695604535811ab7da30cdb4f964559f30d | 2af7712e81d4fdc62f73027223ed7bcf1950cc1d |
| include/gb/ezflashjr/ezflashjr.h | e3c76e2b8ef1bc529ae9423b296292cf79c9fc3d | fbc7d64a4ecc227cd3a4a98aa97e8564e9c766be |

## Compatibility matrix

| Target | Evidence | Reuse decision |
|---|---|---|
| GB X3/X5/X7 | Actual upstream diskio and SPI implementation; X7 reportedly succeeded on one unit, failure on a [Model 17 Rev.C FW1.06 unit](https://itch.io/t/5428194/how-to-you-add-your-txt-files-exactly). | Reusable only after exact hardware mapping, safe state entry/exit, read qualification; not relevant to current Kaico hardware. |
| EZ-Flash Jr | Separate target/build and driver, author reports testing it. | Separate backend, no Kaico register writes. |
| Old Game Gear EverDrive | Actual VGM_player include/gg/everdrive/everdrive.h blob 48fe1ddd5380df0e606c4e00265513cd7e312b6f and include/gg/everdrive/spi.h blob 92b3128fe041c4d377b2517301d0cfac6074d3d3 show Z80 bus register windows unlike GB X-series. | Retain only as protocol comparison; don't use on any GB cart. |
| Kaico/KY 2016 BIOS/OS/CPLD 1 | Vendor archive exact hash and owner documentation, previous BE/BF-window motifs; no independently verified SD/register ABI or proof of availability after ordinary GB ROM launch. | **Transport unqualified; no device-ready provider.** |
| Shiny Relay X7 | Prior pinned fork f38b41dc689741e7a51eb4917077999e754c0600's bridge depends on X7, custom MCU/FPGA and GB CPU WRAM bridge, upstream reports USB test; not stock ordinary-ROM Kaico route. | Retain for future distinct X7 target. |

### New EDGB Classic lead investigation

- [Official original-series support index](https://krikzz.com/pub/support/everdrive-gb/original-series/) exposes an OS directory; no separate driver/API source is listed there. Do not download or install stock Krikzz OS on the Kaico.
- [maniaco007/MGR-GB-OS@07189ff481963aeff6cb0c3d738d89ce786f8f26](https://github.com/maniaco007/MGR-GB-OS/tree/07189ff481963aeff6cb0c3d738d89ce786f8f26) README.en.md blob cba537db38f2b913cd06da84703b6d6a6e3c384a documents real directory and cover screen on a **GB Extreme REVE** cart; the project combines PC-generated directory indices with a derivative GBOS menu. No other board tested. LICENCA.md blob b13ccd89f3e6fb0b28955049df171bea14120f34 is all-rights-reserved freeware with restrictions, no licence grant to original GBOS. Not qualifying a standalone ROM or a redistributable open-source driver. Only public documentation examined; no proprietary payload extracted.
- [Q-Bert-Reynolds/everdrive-gb@312066ffe2c9fbaca0c6e7c190791acd75f77b20](https://github.com/Q-Bert-Reynolds/everdrive-gb/tree/312066ffe2c9fbaca0c6e7c190791acd75f77b20), README.md blob 31916a053e5f11d5d23992f58b70ab05fe447632, is a stock X-series v1.06 menu disassembly, not a Classic driver.
- [ValadAmoleo/Amoleo-OS-GB@9486db350e4852ec1b8aeb032773cf114ec1ce58](https://github.com/ValadAmoleo/Amoleo-OS-GB/tree/9486db350e4852ec1b8aeb032773cf114ec1ce58), README.md blob 885d122a14a88b9801a3b6820af713a0028be170, is GPL-3-or-later own patch code for X7 v1.06 stock menu, explicitly excludes Krikzz binary from the licence. Not Classic transport.
- Targeted GitHub repository searches for EDGB / EverDrive GB Classic / GB OS and web searches for the original mapper's SPI SD interface found no exact, licensed, independently demonstrated Classic Kaico ordinary-ROM transport. This does not establish that no such source exists. Product descriptions and clone reports establish only that the stock menu lists games, not its register protocol.

## What the recovered driver demonstrates (source-level only)

The recovered X7 layer exposes a board-specific SD initialization and a partial-sector read interface: disk_initialize(), disk_readp(buffer, 32-bit LBA, offset, count). Its SPI byte exchange has a hardware busy poll and the control register windows are hardware-specific. Its SD protocol handles initialization, block-vs-byte addressing and single-block reads; it defines a write path guarded by PF_USE_WRITE=0 in the pinned config. That compile-time setting disables Petit FatFs writes **not** mapper/control writes from the reader. User's Kaico firmware differs from the X-series, so the original mapper's register window and access after game launch are unknown.

Existing source review (newly reconfirmed): unbounded busy wait in spi.c; 32-bit sector*512 overflow without SDSC capacity check; cache set after a command success even when data token/read fails; cache stores converted address rather than canonical LBA for byte-addressed cards; two trailing CRC bytes discarded; disk_readp assumes valid offset/count/buffer and caller initializer. These are real code observations, not experimentally confirmed Kaico errors. Do not transplant the write-capable hardware driver or its register enable sequence.

## Safe interface contract to carry forward

Reuse existing R02 double-read verification and R06/R09/R13 geometry/capacity/loop/error model. The shared filesystem source has read-only API: pf_mount, pf_opendir, pf_readdir, pf_open, pf_lseek and pf_read; PF_USE_WRITE=0, FAT32 SFN-only. It does not reconstruct long filenames. Physical provider must implement only an independently qualified `disk_initialize` and `disk_readp` interface, with checked byte bounds/capacity, hard timeout for all polls, independent paired sector reads, CRC/error validation, cache invalidated on any failure and stable LBA, fail-atomic listing, exact identity and native state-restoration proof. Unknown/mismatched profile returns not-ready without physical commands and no fabricated zero-entry success. On current ordinary ROM, header bytes represent the loaded game, not cart controller identity. No hardware commands need to be exposed to the UI. Require separate authorized test on disposable media and preserved backup only after proven non-persistent control behavior, no recovery/firmware changes, power-state safety and stable original mapper/game state.

For current R16 keep the UI listing behind a synthetic read-only fixture and explicitly mark its origin. A host model or emulator-injected sectors are **not** physical Kaico SD access.
