# CHR-R01 — source audit, host-only tests, and CHR-R02 gates
Date: 2026-12-27
Branch: `dev/chr-r01`; protected `main` baseline at `c5cf97a1909414f126b4b939b4aa2e342fd6caac`.

## Evidence classes
- **Repository verified:** read files via GitHub; source provenance and statements below.
- **Offline tested:** `diagnostics/chr_r01_offline_probe.py --self-test` on Python 3.13.5. Synthetic fixtures only.
- **Not verified:** firmware compilation, actual memory/partition/stack or radio budgets, Chromatic/X7 hardware communication, X7 USB-SD directory listing, Bluetooth pairing, return-to-stock behavior on Chris's hardware.
- No firmware flashing, SD writes, cartridge-bus writes, device access or modifications to other project repositories.

## Source revisions and licensing
| Source | Pin | Finding |
|---|---|---|
| ModRetro MCU | `63ed3b62b16768ad2415c9e3b865b438ca40fcc6` | `dependencies.lock`: ESP-IDF **5.3.0**, target `esp32`, LVGL **8.4.0**. `sdkconfig.defaults`: 4 MB configured flash, MCU project version 0.13.8, firmware string 4.6. Configured flash size is *not* verified free space on actual unit. |
| ModRetro FPGA | `a01aa375147943cbcd4a41f41585220d55e0c28a` | Gowin FPGA Designer **1.9.12.03**, `esp32t/evt1_x2.gprj`, `esp32t/build.tcl`, MiSTer Gameboy submodule. Official README documents `openFPGALoader --detect --cable gwu2x` for detection; **do not run any flash command**. |
| chromatic-cli | `a637538ca326df6c8f9483b46426368e5ad62c02` | `PROTOCOL.md` defines Cart Clinic volatile SRAM upload, serial 115200, 4-byte request/reply packets: 0x01 loopback, 0x02 read, 0x03 mapper/cart write, 0x04 flash program. Protocol was demonstrated for a specific compatible cartridge, **not** X7. Source is MIT. |
| untoxa/VGM_player | `d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff` (master) | `include/gb/everdrivex/everdrivex.h`, `spi.h`, `src/gb/everdrivex/spi.c`, `diskio.c`, `include/pffconf.h`. MIT repository; confirm dependencies separately. |
| Pixsel Link | `73f91865b0783a579db5fc1e65057dba90eb9624` (main tree snapshot) | `docs/research/blueretro/Lab18_Investigation_2026-12-18.md` contains hardware-trace comparison and protocol corrections. **Reuse findings**, not firmware. |
| Pixsel EverBoy | `7a48cb5ec5b22a69da6b983305c773e00107d4d8` (main tree snapshot) | Existing README/EB-A05 notes independent FPGA test gates and guarded writes. Different hardware/FPGA, not transplantable. |
| Pocket Milo | `e6a87901e30eaa5e20aaf68054ba62639914ea0a` (main tree snapshot) | Latest main tree has branding assets, not a verified Chromatic camera/IR driver. Recover specific accepted work from branches/checkpoints before reuse. |

Official MCU source `main/board.h` assigns QSPI to FPGA GPIOs 5,18,23,19,22,21 and FPGA UART to GPIOs 9/10. `main/main.c` initializes FPGA tasks, LVGL, SPI QIO transfers and serial REPL. Existing rendering/FPGA communications and real heap budgets must be measured before a Bluetooth task is integrated. There is **no proof native Bluetooth is enabled** on stock firmware. Classic ESP32 silicon capability alone does not qualify Bluetooth functionality, advertising identity, board antenna or coexistence.

The official FPGA project README calls out preservation of firmware version semantics for official updater recovery; the actual installed MCU/FPGA versions and matching official recovery images are unknown. The public FPGA release endpoint identified **v18.14** as latest at this checkpoint (published 2026-10-05), but this is not proof it matches the user's unit or MCU. Source branch pins above are more appropriate for reproducible inspection than a moving release/tag. Note vendor release notes mention FPGA/MCU compatibility gates. Never run updater, `idf.py flash`, `openFPGALoader --write-flash` or firmware restore during CHR-R01.

## EverDrive GB X7 USB/microSD: what is and is not established
Source-specific EverDrive registers: `$BD00` SPI data, `$BD01` SPI control, `$BD0A` unlock key `$A5` / lock `$00`. Card SPI read uses CMD17, SDHC block-vs-byte addressing via OCR. `PF_USE_WRITE=0`; CMD24 code is conditional, does **not** qualify creation of a file, and is off in documented configuration. The low-level `xmit_spi` busy loop polls bit 7 indefinitely: unsafe for automated hardware if the cart stops responding.

Additional code-review finding: `disk_readp` assigns `CachedSector = sector` after accepted CMD17 even if the data token is missing, and `sector` may already have been multiplied by 512 for non-SDHC cards. That can corrupt the cache key and lead to a false cache hit on later calls. It also does not validate `offset + count <= 512` before the memcpy. A future bounded read-only driver should retain original logical LBA, cache only after fully verified sector read, bound retries and reject malformed offsets. **Do not deploy the existing driver unchanged.**

**Security/safety distinction:** `0x02` Cart Clinic read-only USB commands cannot themselves drive the SPI card: X7 SD access requires writes to cart *control registers* (`$BD0A`, `$BD01`, `$BD00`) to enable SPI, clock commands and read results. Those are **not** SD filesystem writes, but they are still physical cartridge-bus writes and therefore are *not authorised yet*. A read-only SD filesystem must never be confused with a wire protocol that uses solely read commands. X7/Cart Clinic command compatibility, cart revision and OS are not yet demonstrated. Stock ChroMagic internal SD management does not prove X7 SD access.

## Offline diagnostic — executed
```sh
python3 -m py_compile diagnostics/chr_r01_offline_probe.py
python3 diagnostics/chr_r01_offline_probe.py --self-test
```
Results: `CHR-R01 OFFLINE SELF-TEST PASS`; synthetic fixture SHA-256 `9d8eb96584a1659bc358d8b72c8944fa67bf8cfc9408039aa4286db66f2163fe`. The script has **no serial, USB, network, filesystem-writing or hardware connection code**; it constructs allowed 0x02 read requests, rejects 0x03/0x04, checks response length/address and parses a synthetic 512-byte sector header. Host platform Python 3.13.5; Python source syntax compiled. Results are a protocol parser sanity test only, not bus or FAT32 functionality.

## Proposed first physical diagnostic — gated and not executed
0. **Nonintrusive inventory**: record exact Chromatic board/firmware as presented by stock menus, X7 PCB/FPGA/OS revision, SD type and backup status, current BlueRetro hardware/firmware and stock behavior. Record serial USB device descriptors only with owner's approval. No software installs or firmware changes required to observe existing screens.
1. **Stock controls baseline**: real cartridge + X7 boots, menu/buttons, audio/display, wired link/IR, RTC and saves documented without modifying them; USB video if available. Do not start unverified Cart Clinic on the live library.
2. **Cart Clinic on test configuration only** (later separate approval): verify official matching SRAM image and hardware recovery; loopback, bounded 0x02 reads of non-sensitive fixed addresses on test cart; FPGA SRAM load and reset both require separate approval. Never issue 0x03/0x04 to X7 as part of this phase.
3. **Disposable X7-compatible SD image/card and nonpersistent bus-control transaction** (later *separate* physical-test approval): inspect revision-specific register behavior; timed `$BD0A`/SPI commands with clean lock/reset, bounded poll and one 512-byte CMD17 sector; request explicit approval for control-register writes despite no filesystem writes. Prefer hardware-safe fixture and halt on any unknown response/timeout. Require two independent reads with matching SHA-256 before any FAT32 traversal; stay read-only.
4. **Then** traverse FAT32 with strict read-only host code and copy/hash one owner-generated, nonsensitive fixture to the host; never alter saves, OS files, filesystem allocation, RTC, cheat/settings data. Mounting X7 as USB mass storage is an **unproven** future feature.

## Bluetooth — protocol roles and first test gates
- First role: **Chromatic as HID peripheral (gamepad)** → **unmodified** BlueRetro MD-GEN HID host. Both Classic HID Device and BLE HIDS feasibility remain untested. Test advertisements/class/Appearance, BlueRetro discovery/filter compatibility, then pairing, one neutral report, input mapping and disconnect/recovery. Inspect license and current board SDK Bluetooth configuration; capture free heap, largest contiguous block, stack high-water and BT/Wi-Fi coexistence behavior using a *future isolated* diagnostic build, not an unqualified installed firmware modification.
- Second, independent role: **Chromatic HID host** for third-party Bluetooth controllers/keyboard. A HID host cannot be inferred from successful peripheral pairing. Keyboard requires repeat, modifier and stuck-key release testing.
- Pixsel Link Lab18 measured 244 prefix records in failed Pixel attempt and 210 prefix records in successful Elves controller attempt (later recovered partial records); detected Nintendo HID descriptor and reports for Elves. Source inspection **corrected** the major-class filter claim: both reported controller-class values match BlueRetro's broad peripheral major class filter. Root cause of Pixel pairing failure is not known; the BLE configuration GATT service is **not** HID report or photo-transfer transport. Avoid identity/vendor spoofing and avoid clearing existing bonds. Raw snoop traces may include private identifiers and keys; keep them private.
- Only after authentic standard HID reports reach stock BlueRetro should a bidirectional custom EverBoy/Pixsel Link protocol be considered. Standard gamepad reports ≠ arbitrary serial link; require a separate transport/firmware design and authorization.

## Reuse without duplicated functionality
Shiny Relay: reference for link-over-Wi-Fi, not X7 direct filesystem access or permissively reusable source by assumption. ChroMagic/ChroMagician: reference for Chromatic **internal** SD and cartridge backup; review X7 v6 reported white-screen compatibility regression before any integration. Pocket Milo: postpone camera SRAM/photo conversion until exact code and genuine capture evidence located. EverBoy: retain independent FPGA qualification/hashes, only interface requirements relevant at this stage. Pixsel Link: reuse Lab18 trace analysis, BlueRetro stock pairing acceptance gates and no-firmware-modification constraints.

Future tracked scope: local Wi-Fi X7 transfers, phone-mediated optional Google Drive backup, GB Camera SRAM extraction, photo gallery/palette PNG export, native GBC IR (not automatically K750i IrDA), virtual Game Boy Printer and model-specific wireless print, original cartridge link and possible EverBoy virtual link. None implemented.

## Required tools, files and open blockers for CHR-R02
- Local: pinned source checkouts with SHA and submodules; ESP-IDF 5.3.0 and target esp32 + LVGL 8.4.0 dependencies; Gowin 1.9.12.03 and valid licence (for independent FPGA build); Python 3.10+, optional openFPGALoader with GWU2X for future **detection only**. Compiler toolchains were **not present** in this CHR-R01 execution environment; no stock build, fit/flash or physical test performed.
- From owner at the appropriate gate: precise 2025 Chromatic hardware and installed firmware revision, X7 PCB/OS revision and disposable backup media, BlueRetro model/build; optional console screenshots and host USB descriptors. **No passwords, account secrets, original saves or commercial games required.**
- Approval A: optional USB descriptor and device enumeration only. Approval B: FPGA temporary SRAM Cart Clinic load + reset with proven official restore. Approval C: cartridge control-register write-only-to-enable-read with disposable/test media. Approval D (future, out of scope): filesystem writes and firmware flashing. No implicit progression from A to D.

## Reproducible source checks (read-only)
```sh
git clone https://github.com/ModRetro/oss-chromatic-console-mcu.git mcu
git -C mcu checkout --detach 63ed3b62b16768ad2415c9e3b865b438ca40fcc6
git clone https://github.com/ModRetro/oss-chromatic-console-fpga.git fpga
git -C fpga checkout --detach a01aa375147943cbcd4a41f41585220d55e0c28a
git -C fpga submodule update --init --recursive
git clone https://github.com/untoxa/VGM_player.git vgm
git -C vgm checkout --detach d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff
git clone https://github.com/kingbootoshi/chromatic-cli.git clinic
git -C clinic checkout --detach a637538ca326df6c8f9483b46426368e5ad62c02
```
For an eventual offline MCU build, after provisioning exact upstream dependencies, the safe build-only command is `idf.py set-target esp32` followed by `idf.py build` in an isolated checkout; **never combine `flash` or `monitor` with the build command**. Record successful tool output/build artifacts before claiming a reproduced build. No source imports into this repository are required yet; retain upstream license notices for future derived code.

## References
- https://github.com/ModRetro/oss-chromatic-console-mcu
- https://github.com/ModRetro/oss-chromatic-console-fpga
- https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/PROTOCOL.md
- https://github.com/untoxa/VGM_player/tree/d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff
- https://github.com/chrismilne300/Pixsel-Link/blob/main/docs/research/blueretro/Lab18_Investigation_2026-12-18.md
- https://github.com/chrismilne300/Pixsel-EverBoy/blob/main/EB-A05.md
- https://github.com/cursedtoast2/ChroMagician/issues/5
- https://shinyrelay.com/docs/
