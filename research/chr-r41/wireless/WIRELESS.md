# CHR-R41 — Magic Trick beta.40 wireless reuse qualification

## Source baseline

Upstream https://github.com/agentichunter-blip/magic-trick, tag v1.0.0-beta.40 resolves through the GitHub refs API to commit 9dc18ecb9a589351354b14075f31cc36bcf046de. The pinned README records installer beta.40 and MCU beta.23. License GPL-3.0; retain notices and fulfill corresponding-source obligations for distributed derivatives. See source_manifest.json for Git object identifiers; pinned tree: https://github.com/agentichunter-blip/magic-trick/tree/9dc18ecb9a589351354b14075f31cc36bcf046de.

| Source | Git blob | Reuse |
|---|---|---|
| mcu/main/wifi_files.c | 40daa237af5d96ceffca80ee980c6154dd7ad004 | Router HTTP service and ownership |
| mcu/main/wifi_file_store.c | ee10c01f3be705e5a434d24104c688d2496a81a1 | Path validation, CRC, upload transaction |
| mcu/main/wifi_network.c | 2312e24553df59f85c2e71ec2025807b082542bb | WiFi station join/scan |
| mcu/main/wifi_credentials.c | a4305f5ec5048d19a9edfcf29b38ee02e6b83ec7 | NVS credentials |
| mcu/main/sd_card.c | 745eb5d86560947f00c19486e0a0a70636701894 | ESP SDMMC physical storage mount |
| installer/library.py | 4fc52915ef4a624667d9b08b0eb717f54f165163 | Reusable Target / WifiTarget client |

## Protocol

ESP-IDF v5.3, conditional CONFIG_CHROMAGIC_WIFI_FILES, ESP HTTP server, FatFs/SDMMC, Wi-Fi and NVS; CMake embeds wifi_files.html. Router Wi-Fi station mode, not active hotspot. No Bluetooth transfer implementation. HTTP port 80 is plaintext; limit use to a trusted local network.

POST /api/session exchanges six-digit displayed code for 32-character token, carried in X-ChroMagic-Token. Five failures cause a 30-second cooldown; idle expiry 10 minutes. Host/Origin checks. GET /api/status, /api/list?path=... (NDJSON name, directory, size), /api/file?path=... (binary), /api/checksum?path=... (CRC32 and size). PUT /api/file uploads up to 128 MiB, bounded chunks, refuses overwrite, temporary .cmwifi file flush/fsync/close/rename. Additional mkdir/delete/cart flash/save routes mutate state; withhold until explicitly authorized and qualified.

## Kaico boundary

wifi_files.c joins paths beneath SDCARD_MOUNT_POINT (238–245), file routes (311–433) distinct from cartridge operations (435–620). Transfer entry takes PCBackup_BeginWireless, calls SDCard_MountPhysical at 672, starts Wi-Fi, CartBackup_SetPCMode, drains HTTP, unmounts, releases owner. sd_card.c 221–228 initializes ESP SDMMC 1-bit host; SDCard_MountPhysical at 263 bypasses internal store. No proof this can reach microSD behind Kaico CPLD. Generic cart flash/save API is not a flashcart directory reader. Upstream README reports hardware Wi-Fi and cart flash on MR.TETRIS, not Kaico.

Wireless factory app partition 0x260000 size 0x1a0000, compatible MCU/FPGA/partition layout required. To preserve stock firmware, qualify source/client offline; do not install. Normal .gb ROM lacks automatic access to ESP Wi-Fi/SD. A separately qualified Kaico backend can reuse target abstraction; physical SD register interface remains unresolved.

## Executed host tests

- Exact upstream wifi_file_store_test.c Git blob 65eb637c3b4b9c3de8ad5b5faecaf24bafd506c0: GCC 14.2 -D_GNU_SOURCE -Wall -Wextra -Werror -O2 PASS bounded path decoding/traversal, upload no-overwrite, cancellation cleanup, empty file. ASan/UBSan PASS with leak checking disabled because of LSan sandbox ptrace failure.
- Exact upstream wifi_network_test.c Git blob 9aa180e33c39c4d4c9226b786a7f28ef18ae71f4 and upstream stubs PASS station-only, scan/connect/retry/saved network/forget/cleanup.
- Exact upstream wifi_credentials_test.c Git blob 0d278d5fb4b9b46552cce1c90ccb824c07f000f9 and upstream stubs PASS validation/atomic record model/corruption/storage failures/forget.
- Original fixture read_only_client_fixture.py reuses AST classes from pinned installer/library.py with mock urllib transport, passes 4/4 tests: pairing/list encoding, binary read with CRC, wrong CRC rejection, missing physical SD refusal. Seven mocked requests: one POST session, six GET, zero real network or storage mutations. See client_receipt.json.
- Upstream HTTP test examined but not executed; LVGL/cJSON dependencies not qualified.

No real hardware tests, cartridge reads/writes, ROM launch or firmware flash executed here. Upstream approximately 40 KiB/s speed estimate not independently measured.

## Proposed integration

Keep Kaico adapter separate from stock MCU/direct SDMMC. Confirm matching mapper/OS driver and sector reads before connecting to reused WiFi client or directory service. First physical diagnostic should enumerate a distinct homebrew directory, download a small known marker, compare size/CRC/SHA256 with PC, then repeat after authorized PC-only marker change and power cycle, and test absence of media to rule out cached/static listing. Do not write to cart, saves or firmware. Once separately authorized and read path proven, use spare backed-up card, unique original homebrew filename and no-overwrite transfer; readback verify before native launch. Custom title/box art are later client-side metadata tasks.

Result: host components/protocol qualify for reuse; physical stock Chromatic and Kaico SD access are unqualified.
