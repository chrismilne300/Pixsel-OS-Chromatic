# CHR-R21 — Existing Kaico/EDGB prior art and driver compatibility audit
28 December 2026. Offline source/host mock only. No physical access, firmware installation, vendor-ROM execution, authentication modifications, or SD/save changes.

## Outcomes
No independently verified, source-licensed custom OS or SD driver that names the owner's **Kaico Flashmaster ED PRO, KY Technology, BIOS/CPLD/OS 1 (ASM date 16.12.2016)** was identified. Several credible related targets exist; none establishes a safe physical entry/exit or recovery for this cartridge. Avoid another filesystem parser: R16/R17 already reused MIT Petit FatFs and R19/R20 already provide paired-read/sticky-fault validation.

| Lead and precise source | Evidence and compatibility | Reuse decision |
|---|---|---|
| [Kaico downloads](https://www.kaicolabs.com/pages/downloads), [product](https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart) | Manufacturer GB/GBC download listing. Existing owner archive previously qualified: ZIP SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; member a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae; not independently hash-matched to current site binary. | Exact prior archive remains static reference only; no source licence, installed revision or persistence/recovery proof. |
| [GBAtemp EDGB discussion, page 2](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/page-2) | Posts #21/#24 identify alternative v4 builds on Game Flash GB PRO+ Low Power Consumption; #25 reports working firmware on related hardware; #30 by Peeteris identifies **GB Pro+ Rev.H from 2024**, and #31 is another positive report. Searches for “Kaico” on [page 1](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/), [page 2](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/page-2) and [page 3](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/page-3) found no matches. | Related sideloading precedent only. No source licence, no exact Kaico fit, no qualified recovery; no modified binaries accessed. |
| [2020 Game Color review](https://blog.marg.host/2020/08/02/game-color-edgb-flash-cart/) and [ConsoleMods wiki](https://consolemods.org/wiki/Game_Boy%3AEverdrive_GB) | Reports KY Technology OS1 from 2016 and old pre-X-series mapper architecture; wiki distinguishes classic clone family and later X-series. | Context, not a definitive PCB or register-level match. |
| [Saturnu EDGB loader reupload](https://gbatemp.net/download/saturnus-edgb_loader-libgbpak-demo-tool-known-as-gb64-for-ed64.39710/) (15 Feb 2026), [libgbpak source](https://github.com/saturnu/libgbpak) | N64 Transfer Pak/ED64 route for original EDGB and clones; not X-series. It is a cartridge transfer/save tool, not evidence for a handheld-side SD read API or Kaico firmware/recovery. No licensed loader source verified. | Do not use for current read-only listing; no binary obtained. Potential technical correspondence only. |
| [TXTReaderGB source](https://github.com/RodrigoCard/TXTReaderGB/tree/b473b93aa8e83988a23dc35e83aa2093d51cf00b) MIT, exact revision b473b93aa8e83988a23dc35e83aa2093d51cf00b | README records success with EZFlash Junior and X7, but author explicitly reports two old clone failures. [Itch report, 16 Oct 2025](https://itch.io/t/5428194/how-to-you-add-your-txt-files-exactly) documents both TXTReaderGB and VGM Player failing to list files on genuine X7 Model 17 Rev C (20.02.2018), firmware 1.06. | R16 already uses its Petit FatFs. X-series physical transport is not transferable to classic Kaico as-is, for compatibility and safety reasons (measured below). |
| [VGM Player](https://github.com/untoxa/VGM_player), [v1.4.2 source/release history](https://www.smspower.org/Homebrew/GBDKVGMPlayer-GG) MIT | GB target explicitly X3/X5/X7 and EZFlash Jr; old Everdrive support refers to GG, not GB Classic. Version 1.4.1 addresses X carts; v1.4.2 fixes GB buffer overrun. Parent source of TXTReaderGB. | Already inherited indirectly. No independent classic GB/KY transport documented. No audio retrieved or rendered. |
| [MGR-GB OS](https://github.com/maniaco007/MGR-GB-OS), [author report](https://www.reddit.com/r/Gameboy/comments/1y2mt2n/mgrgb_os_portuguese_menu_with_color_covers_and/) | Author report names EverDrive GB Extreme REV.E, not Kaico. Freeware/binary-only per author. | Reference only; no licence for incorporating implementation and no exact board claim. |

## Exact X-series source recovery
Pinned Git revision above. The existing R16 source hashes match. Fetched text-only disk control module through GitHub content service and checked Git blob hashes; no firmware or upstream binaries. Files retained under `upstream/` for local host reproduction, including MIT licence (Rodrigo 2025/Toxa 2024) and embedded ChaN notice. Real device-side SPI files were inspected statically only; their addresses, hardware commands and mapper operations are not included in the mock or this report.

| Upstream path | Git blob SHA-1 |
|---|---|
| `src/gb/everdrivex/diskio.c` | 66f6cf8b989c805ce62aa7c29230258c4d42e884 |
| `include/diskio.h` | a1430d17b7ce0d158a9b8b205c633b4d823e4825 |
| `include/pff.h` | 78e9e50cc34730cf13a52c9f6503fae042fb7709 |
| `include/pffconf.h` | 2146c201173afe7cba8cb82a4ac3193419e6daca |
| `LICENSE` | 0570f8ba54384ba8ac0bd798c4f65a9c5c50f238 |
| `README.md` | 9012e5f7aed4a0e8fce6b40afbe803ca70cc94db |
| `Makefile.targets` | 0589eb69f6f265badf4498ede32aa903bfeea140 |
| `Makefile` | 66b5bbc92da5b4698b1568959e24313298a1af4a |
| `src/gb/everdrivex/spi.c` (static inspected only) | c4c1b910e6a1cf5c981ec38586e4d206570a088d |
| `include/gb/everdrivex/spi.h` (static inspected only) | f9ac5dda32e99d7fee1a72701ab81ee94199e30b |
| `include/gb/everdrivex/everdrivex.h` (static inspected only) | 9dbf2e5e04a358b5eb39a85fdd223a4603b1f5e0 |

The GB build targets in Makefile.targets are `gb-everdrivex` and `gb-ezflashjr`, and `everdrive` targets without the X suffix are for GG/SMS. There is no Classic EDGB GB target in that list. The X-series driver opens/closes a model-specific register window, has a low-level unbounded busy-poll in SPI transfer even where high-level loops use counters, and does not expose independently checked media identity/geometry. This is not a safe menu-mode callable vendor API on the Kaico.

## New measured fault reproduction (not a rewritten driver)
`mock_test.c` compiles the unmodified, exact licensed disk control file in a host process with **abstract scripted mock SPI functions only**; no real SPI, I/O, mapper ROM, physical addresses, SD card, file payload, or serial/USB. It directly seeds private type/cache state as fixture conditions rather than invoking card initialization. Three deterministic fault paths reproduced, with GCC warnings-as-errors and UBSan. No disk write symbol linked (upstream write setting disabled). See exact `test_receipt.txt`.

1. Bad data CRC: the upstream read accepts a 512-byte 0x5A fixture with supplied CRC zero, while an independently calculated CRC-16 is 0x3D1F. The original implementation discards received CRC bytes rather than validating them.
2. Invalid data token: first request returns RES_ERROR, but the cache key is nevertheless updated. Retry of the same LBA returns RES_OK and older sector data with **zero new read transactions**. This proves a concrete reason not to use this implementation for R19's independent pair contract.
3. Byte-addressing conversion aliases the logical cache key: a valid fixture read of logical LBA 2 causes a later request for logical LBA 1024 to return its cached bytes without new transactions.

The test deliberately does not exercise out-of-range pointers/counts or physical initialization. The mock demonstrates source behavior under scripted states, not real-world failure probability or X7 device qualification. R19 refuses wrong bounds, no identity, out-of-range/unlisted sectors, partial and inconsistent paired data; R20 provides token/CRC/deadline/cleanup validation in offline model. Those existing implementations solve these defects at the abstract boundary; no new parser or duplicate driver justified.

### Reproducibility
Use existing R16 pinned files, exact text-only upstream disk module and the host mock. If the upstream folder is absent, obtain only permitted source texts listed above at pinned revision (map src/gb/everdrivex/diskio.c to upstream/x_diskio.c, other headers into upstream/, licence into upstream/LICENSE). Run `./run.sh`; it checks all five Git blobs, compiles host-only, checks write symbol absence, removes generated temporary executable. The mock deliberately substitutes `mock/spi.h` and `mock/gbdk/platform.h` for physical platform bindings.

## Next decision
**Reuse accepted PFF + R19/R20 validated read-only layer. Do not bind unqualified X-series code or modified firmware to the Kaico.** The remaining narrow gap is the exact installed cartridge's documented/qualified read-mode interface, bounded cleanup and nonpersistent entry/exit, not ROM-browser logic. Ask Kaico for the exact owner board revision, official read-only menu API/protocol or source licence, actual mapping and safe recovery guarantees before any live override. No device-side build or write is authorised by this audit.
