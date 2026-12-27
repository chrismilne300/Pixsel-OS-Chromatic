# CHR-R11 — Reuse and first picture host qualification

27 December 2026. Branch dev/chr-r11, parent fa32b13d5cf4273ccc6f57caa72a22a639a8c967 (R10). Chris selected Pixel 7 -> Chromatic via Bluetooth. Three specialist agents plus coordination. No physical console or flashcart access, serial/JTAG handles, pairing, RF activation, firmware, live save or media writes. No master merge or release. Preserve official recovery and native play.

## Independently reproduced evidence

| Gate | Result | Exact source and hosted evidence |
|---|---|---|
| Pixsel Link PLM01 photo codec | PASS: 104 deterministic patterns, 1,490,944 pixel indices, exact round trip and guards. Three existing user-owned blobs recovered unchanged. | ce302cdcabf3d595d3f822ff9c93f3c56a9f4aa7 [52150206182](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52150206182) |
| Actual upstream Petit FatFs | PASS: 43 exact source identities, 10 equivalent LF-normalized sources, four fixture tests, 1,103 bytes each, 62 identical local/CI result markers. No write symbols. Real mapper/SD transport not invoked. | bc553866529da222dce471b7bee901207c284f8f [52150587781](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52150587781) |
| Android sender and receiver | PASS on host against original Java methods, V3.5 f2fadabee9b05df1f62c9c97354813d1f8de943a and V4 1ad31a97f90315da7403585d9ad64f6e9c1ca3fa; identical packets, 39 split boundaries, 320 single-bit corruption, 39 interruption cases and more per version. 32x32 packet generation only; receiver deliberately rejects it. | ac840cd68a400ba0a9b991642ca0dea6ad64530c [52151588657](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52151588657) |
| Sender -> parser -> stock LVGL | Initial zoom test FAIL retained (3ed8176a90d541cc5f97a8515355f82e3c38b16b, run 52150880654). Corrected source-proven inverse zoom rounding oracle and stronger retest PASS: two 4x4 fixtures, 92,160 native/teardown and 2,048 zoom checks including chroma-key case. Actual 2,048-byte crop SHA256 1a927f89a6013611fe7e93ef7e5e4bf32da234775fccbc2a2b660c1543c3d657. Host crop not hardware. Zoom origin gives narrow first cell and background edge, not exact nearest-neighbor presentation. | ac840cd68a400ba0a9b991642ca0dea6ad64530c [52151588750](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52151588750) |
| Shiny Relay fork | Found from Chris's Reddit lead. Upstream reports real X7 USB small new file creation/readback with SRAM/active save comparisons; failed early attempts retained. Independently reproduced 19 upstream Python fixture-only tests (two requiring PyFatFS omitted, not PASS). Native Wi-Fi/AirDrop X7 integration reported simulation-only; no physical RF or picture data-type qualification. | [Pinned fork f38b41dc689741e7a51eb4917077999e754c0600](https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600) |

## Reports
- [Recovered Pixsel Link/Pocket Milo/EverBoy evidence](CHR-R11_PLM01_RECOVERY.md)
- [Existing flashcart reader](CHR-R11_FLASHCART_FILESYSTEM_REUSE.md)
- [Bluetooth picture transfer](CHR-R11_BLE_PICTURE_REUSE.md)
- [Stock renderer, USB capture and ChroMagic](CHR-R11_PICTURE_DISPLAY_AND_STOCK_USB_REUSE.md)
- [Shiny Relay source fork investigation](CHR-R12_SHINYRELAY_X7_REUSE.md)
- [Current V4 sender hosted receipt](../evidence/CHR-R11_BLE_PICTURE_SENDER_DUAL_CI.txt)
- [Successful renderer receipt and actual crop bytes](../evidence/CHR-R11_LVGL_RETEST_CI.txt)
- [First renderer failure](../evidence/CHR-R11_LVGL_FIRST_FAILURE.txt)

## Decisions
1. Use existing Adafruit Bluefruit LE Connect V4 Android and Nordic UART Service (NUS), original framing. First proof 4x4 RGB565, 32 payload bytes, 40 wire bytes. Android graphics stand-ins, not installed phone APK/RF. Only complete valid frame, no partial drawing; checksum simple sum not security. Stock does not expose the qualified receiver or permission lifecycle. BlueRetro HID separate; use existing LVGL stable RAM descriptor on owner task, no DMA/QSPI changes. No no-cart behaviour claim.
2. Prefer Shiny Relay X7 bridge over new mapper/SD protocol. The fork uses the same TXTReaderGB pin recovered here, adds WRAM bridge using real GB CPU, bounded USB console, X7-specific controls and firmware/FPGA layout/staging changes. Default CMD24-disabled read path still needs cartridge control writes and cartridge restart; two SRAM captures and Pokémon Yellow-specific gate are not generic non-invasive probes. No install, probe, mapper commands or live save access. Kaico different/unqualified. Retain GPL/third-party notices if importing; review exact recovery diff. Prior independent read-only fixture validation remains valuable.
3. Shiny Relay GPLv3 firmware/FPGA, other component terms. Earlier R11 BLE note that source was not found is superseded by Chris's lead. Local Wi-Fi/TLS and Apple AWDL for ROMs are not Bluetooth photo/PNG or Android Quick Share proof. Reuse network window/transport for future arbitrary data and EverBoy link. ChroMagic PCSD addresses internal SD, not X7 cart; don't launch serial clients yet.
4. Pocket Milo UI07K/L previous SameBoy results recovered, not rerun. Preserve native Game Boy Camera PRINT receive and exact album format (160x144 edited album vs PLM01 128x112 2bpp packed). EverBoy dev/eb-a21-diagnostics bee0c6c056d99f8eda3f2b3b37d79fe964f4aea5 concerns audio/latency/volatile state diagnostics; no link/photo/camera-specific changed path found in main-to-branch comparison, not exhaustive. No other project branch changed.

## R12 gates — no physical writes
- Build isolated never-called NUS service using exact Espressif NimBLE source/prior IDF build gates; RX write-with-response, TX notify/CCCD, bounded mbuf assembly, checksum, explicit one-peer authorisation, disconnect/timeout/epoch cleanup, no persistent bonding, NVS erase or auto advertising. Reuse parser and stock LVGL; no BLE callback to LVGL. Link-only symbol/size/partition/asset gates and host callbacks; R10 static DRAM spare 5,140 bytes is not runtime heap. Target runtime heap/stack/power and boot remain physical gates.
- Reuse fork and run omitted PyFatFS checks, exact SameBoy native bridge tests, source differences, matched 5.3.4 / RGBDS, recovery compatibility. Read-only X7 candidate after transport proof, disposable SD and separate approval; fixed original file <=4096 bytes, digest only. No Kaico presumed compatibility.
- Proposed future test, NOT authorised here: recovery-confirmed compatible firmware, specific approval for any flash/connection, benign non-save-writing cart if OSD gate requires it; begin 4x4 test card and With Response, display in RAM only, verify colour/orientation, tear down session without persistence, verify gameplay/USB/cart. Then gate 32x32 2,048-byte payload and real picture. Phone app install optional preparation, not hardware test.
- Retain all R01-R10 priorities, unmodified BlueRetro, native Bluetooth controller/keyboard, wireless transfer, optional phone-mediated Google Drive, camera extraction/gallery, infrared, wireless printing, EverBoy connectivity. No retirements.

Stop before physical device writes.
