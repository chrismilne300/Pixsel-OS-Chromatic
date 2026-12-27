# CHR-R03 — Build-only and transport qualification

27 December 2026. Research branch `dev/chr-r03`, based on CHR-USB-01B (`c1e2e1aa47b46bc01bebd0a60591ce6a0690d169`). No hardware operation was performed during R03. Do not install or flash the resulting builds.

## Status and evidence

| Gate | Result | Qualification boundary |
|---|---|---|
| Stock MCU compile/link/partition check | PASS (compile only) | Exact dependency qualification FAIL; lock regenerated. No recovery proof or binary-equivalence claim. |
| Espressif ESP32 HID device example | PASS | Hosted build only; no pairing, integration or runtime. |
| Espressif ESP32 HID host example | PASS | Hosted build only; no controller or keyboard runtime. |
| FPGA CDC control-line source model | 19/19 PASS | Synthetic offline events; not captured Windows USB traffic. |
| Windows USB inventory validation | 8/8 PASS | Host fixture tests; actual Windows PnP query not run. |
| BlueRetro original HID parser + recovered Lab18N MAP | PASS | Original parser C with host ABI/heap/log stubs; not real BlueRetro radio/firmware or output routing. |
| FPGA build / recovery / Kaico SD filesystem | OPEN | No physical accesses, no cartridge protocol qualification. |

Actual host output: [CHR-R03_HOST_TESTS.txt](../evidence/CHR-R03_HOST_TESTS.txt).
Actual CI excerpts: [CHR-R03_CI_EXCERPTS.txt](../evidence/CHR-R03_CI_EXCERPTS.txt).
Full CI run: https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52131877054 (commit 6672ccbce11b4c14cf646db6cab96abc9834f7df).

## MCU compile baseline and dependency discrepancy

- ModRetro/oss-chromatic-console-mcu: `63ed3b62b16768ad2415c9e3b865b438ca40fcc6` (Publish v4.6; MCU project 0.13.8); installed label reported owner FW 4.6 / MCU 0.13.8 / FPGA 18.14, not binary equivalence.
- Espressif/esp-idf: `e0991facf5ecb362af6aac1fae972139eb38d2e4`, v5.3; SDK target esp32; actual container image `espressif/idf@sha256:89df2532b2f5df278a8cca6a06358f6e615628aabeb0f7e639e27646a23208d7`.
- Stock MCU source `dependencies.lock` blob `275d15d582966f6f6ef2283104b73d1b197a66dd`, LVGL 8.4.0. CI observed component manager defaults lock schema 1.0.0 while released source lock uses 2.0.0. Manager re-solved dependencies and rewrote lock (still reported LVGL 8.4.0; same version alone does not prove same contents).
- Before SHA256 `f82d0aa8d5404d1cd3042cb569bdaf8a6e3638cf7e23951252bdd8b0f7ef2f08`; after `dbb24081fad51227b850683a1a4b19436f3c19df894c7a16988ed5cec61da9e3`. Strict equality gate exited 1. Stock job did not reach binary hash or tracked-file-diff gate; no claim of clean post-build tree or original binary fidelity.
- Actual compiled stock application binary 0xBEB10 = 781,072 bytes. ESP-IDF size report 780,960 bytes excluding padding; smallest app partition 0x100000 = 1,048,576 bytes, remaining 0x414F0 = 267,504 bytes (26% reported). Bootloader 0x6880; 0x780 left in existing bootloader allocation. No change to bootloader, partition layout, NVS or MCU source outside disposable build checkout.
- SDK examples passed under same pinned SDK. Device application 0xE45F0 bytes, host 0xE5CC0 bytes, sample app partition 0x177000 bytes. Separate samples use different configuration and a larger app partition; sizes are not incremental integration costs. Preserve stock layout and measure real incremental cost instead of replacing stock application or expanding partitions.
- Both examples are reference code, not installable Pixsel firmware. Device sample includes NVS erase on initialization failure and sample-generated reports; host sample scans/connects as a demo. Neither shall be deployed. No runtime qualification yet.
- Next: recover the exact compatible component-manager tool version, log its identity, record full diff and verify LVGL component integrity against released lock, then repeat strict gate. Do not silently accept a regenerated lock to make CI green.

The workflow is hosted only, uses read-only checkout mount, no physical USB passthrough, and no deploy/artifact upload. It logs image digest, SDK commit, submodule status, build sizes and temporary binary SHA256 for passed jobs; build outputs removed with temporary directory. Re-run using the observed digest for an identical container, and activated SDK. No physical USB attached to build environment.

## USB safe diagnostic

Owner screenshots previously established Windows USB Serial Device (COM5) VID 374E / PID 0101 / REV 0200 / MI 02, camera Chromatic - Player 01 same VID/PID/REV MI 00, and GWU2X VID 33AA / PID 0120. User reported COM5 disappears when unplugged. No COM handle, camera stream or JTAG opened. See [CHR-USB-01](CHR-USB-01_STOCK_ENUMERATION.md). PID low byte varies with player number; COM assignment may change.

FPGA official source `a01aa375147943cbcd4a41f41585220d55e0c28a`:
- `esp32t/src/top.v` blob `fa60189ec47c85caad67815f07bdb326cfab59cf`, lines 661–704.
- `esp32t/src/rtl/USB/USBUVCUART/usbuvcuart_top.v` blob `a7873cda612cf8adaf297bca17f6b96366e85f1b`, lines 680–681 and 748–762. CDC SET_CONTROL_LINE_STATE maps to DTR/RTS.
- `usb_video/usb_descriptor_video.v` blob `3f6f2a0193107c2b238cb8b8438f8ae1764218e5`: UVC control/stream interface 0/1, CDC control/data 2/3; CDC data-IN 0x83, OUT 0x03 and interrupt IN 0x84.

Internal EN and IO0 request truth table, source model with USB lock asserted (not pin timing or proof of physical state):

| DTR | RTS | EN request | IO0 request |
|---|---|---|---|
| 0 | 0 | 1 | 1 |
| 1 | 0 | 1 | 0 |
| 0 | 1 | 0 | 0 |
| 1 | 1 | 0 | 0 |

At loss of USB lock internal requests return high. Generic serial open/close can assert lines even without transmitting bytes. Stop before COM open. The first diagnostic remains Windows PnP inventory (already performed manually), not a UART probe. New optional tool `diagnostics/chr_r03_windows_inventory.py` defaults to synthetic tests; explicit `--enumerate` is a fixed Windows PowerShell Get-PnpDevice -PresentOnly listing, filtered/redacted to endpoint role/VID/PID/interface/COM/status. It does not open serial, video, JTAG, disk or USB handle. Actual Windows execution is untested; no need for owner to run it now. If an eventual Windows test fails or identity is ambiguous, stop. Do not install drivers or change settings.

`diagnostics/chr_r03_cdc_model.py` validates a normalized *post-enumeration* trace fixture. Exact CDC GET_LINE_CODING request and its seven-byte reply, UART bulk IN and bounded notification IN only. Reject all line-state SETs including value 0, all bulk OUT even zero length, unknown endpoints/control, resets/gaps/disconnects, incomplete and oversized capture, no payload. No capture or USB request generator. The complete=True argument is an asserted fixture property, not actual proof. A clean audit is retrospective and cannot prevent a reset; do not test open/close on the owner console yet. Next qualify the real host stack and recorder with an isolated emulated/test USB endpoint; demonstrate complete capture including setup/status and open/close, errors and resets. Separately approve actual hardware test only after recovery and no cartridge, not with a live save.

## Bluetooth: reuse and direction

Two different roles, not interchangeable:
1. BlueRetro first: Chromatic as HID controller/peripheral, unmodified BlueRetro as HID host. Reuse Pixsel Link Lab18N's minimal PAD descriptor and profile/connection research, not branded-controller impersonation.
2. Controller/keyboard into Chromatic: ESP32 as HID host, controller or keyboard peripheral; separate later input-routing work, not proven by role 1.

Recovered actual Lab18N `Profile.java` from Pixsel Link revision `160356304831a9fb02246b905ebb27b399f21332`, blob `d78794dfa42477afe5940a9aa90da01ef3c7fd5c`. Source-backed exact MAP 41 bytes, SHA256 `207597e6bae300a957f5af3a9eb9e90ec689111e38da8a71bf91c1c6d511dd19`. Built original BlueRetro parser at `c9327e7a9810b65b1057117f9d1fd1fb53cbafc2` against stubs on Linux GCC 14.2.0 with UBSan; source and headers hash-checked. Earlier Lab18K study pinned a different BlueRetro revision (`ddfc31be1fa14a53bfea5b0afd38305c12d5724d`); this is a new parser qualification, not proof for that earlier revision or the owner's installed stock BlueRetro firmware.

Actual parser result: Report ID 1, 3-byte payload, PAD type, eight buttons at bit 0, signed X and Y at bit 8 and 16, logical range -127..127, no report ID 2, report frees successfully. No real radio traffic or pairing. The recovered Android work qualified local GATT/advertising but not HOGP pairing. This C reproduction provides additional parser evidence only. Before radio test, recover actual host firmware identity from owner's stock adapter, choose its supported transport, review security/subscription/reconnect conditions, preserve genuine input route and native games, and qualify incremental MCU resource use. Do not alter BlueRetro or pair physical hardware at this checkpoint.

## Cartridge and wider roadmap

X7 not currently available. Kaico Flashmaster Pro is an alternate investigation target, not an assumed clone of X7. Owner stock photos show CPLD 1, BIOS 1, OS 1, GBC, 2016-12-16 assembly date, KY Technology branding; no validated register mapping or direct microSD access. Reuse R02 recovered driver and cache-failure/replacement model evidence; do not reuse register addresses across carts without proof. First real cartridge diagnostic should identify mapper and then prove safe read-only sector/filesystem use on disposable media following protocol audit; no raw commands yet. No save writes, format, firmware changes or cart swap while active. X7 remains separate target.

Shiny Relay and ChroMagic reference reviews and future functionality remain research scope: wireless transfers, Google Drive, camera extraction, infrared, wireless printing, photo management, EverBoy connectivity. No new implementation approval implied.

## Reproduction (host only)

Run from repository branch checkout:
```sh
python3 diagnostics/chr_r03_cdc_model.py
python3 diagnostics/chr_r03_windows_inventory.py
python3 diagnostics/chr_r03_blueretro_parser_repro.py /path/to/pinned/BlueRetro /path/to/pinned/Lab18N/Profile.java
bash -n tools/chr_r03_build_only.sh
```
The parser script verifies each source file by SHA256 before executing. It compiles in a temporary host directory; modified/missing upstream sources fail closed. CI run link gives exact build actions and full logs.

## Release/recovery boundary

No soldering, firmware flash, serial open, FPGA programming, cartridge access, save modifications, radio pairing, driver installation, or actual firmware recovery was performed. Do not promote stock compile result to exact firmware qualification. FPGA tool build, original updater/recovery proving, SD access and radio interoperability remain blocked at hardware gates; user need not reconnect anything now. Research branch only; main remains unchanged.
