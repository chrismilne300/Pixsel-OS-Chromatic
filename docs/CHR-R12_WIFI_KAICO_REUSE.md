# CHR-R12 — Wireless transfer reuse and Kaico automatic catalogue gate

27 December 2026. **Host-test and source qualification, no physical device access.** Owner currently has Kaico Flashmaster Pro, not EverDrive GB X7. Preserve those distinct profiles. No device command, serial/JTAG open, live save or SD card access, physical transfer, firmware flash or cartridge erase/program operation was performed. No actual Wi-Fi radio was exercised; host networking was local loopback only. This report complements the existing R11 filesystem reader and R12 Shiny Relay source review, not a new cartridge driver.

## What can be reused right now

| Component | Status at exact source pin | Target | Qualification limit |
|---|---|---|---|
| Magic Trick v1.0.0-beta.17 Wi-Fi Files | Six original host-test groups pass independently | Internal Chromatic SD, on-device HTTP/CLI/browser service | Does not implement external Kaico microSD reader |
| Magic Trick installer game-cart image | Existing distinct cartridge-flash format; author reports tested MR.TETRIS cart | Compatible rewritable cart's NOR flash, not the cart's microSD | No exact Kaico support established; not safe to test CFI/flash on it |
| Shiny Relay X7 wireless destination | 333 actual upstream host state-machine assertions pass | Official X7 microSD through custom bridge | Simulation only for integrated wireless destination; actual hardware qualification not complete |
| R11 Petit FatFs | Previously independent local and hosted synthetic fixture PASS | Reusable volume/dir/read layer | Hardware sector transport remains unknown for Kaico |
| R06–R10 Kaico analysis | Owner image facts, vendor archive provenance and static candidate windows | Owner's KY Technology cart | No mapper/SD operation qualified, no transport driver to execute |

## Magic Trick existing Wi-Fi software: exact source and findings

[agentichunter-blip/magic-trick, beta.17, commit 1d687d20de6303ba2d55ad99300f57967600ab0d](https://github.com/agentichunter-blip/magic-trick/tree/1d687d20de6303ba2d55ad99300f57967600ab0d). README's release installation link is beta.17, but version prose still says MCU beta.11: don't use that stale field as actual installed firmware ID. README records author hardware testing of internal SD transfer and MR.TETRIS game carts; it also warns stock updater cannot reflash Magic Trick's FPGA until its uninstall path restores a compatible setup. Our local tests did not install, update, verify recovery or infer compatibility with owner hardware.

| Source at that commit | Exact Git blob | What it implements |
|---|---|---|
| mcu/main/wifi_files.c | 4cebb13bb00dcd2b9c324894384d8c05b951ad2b | HTTP auth, browse/upload/download, and separate cart flash endpoints |
| mcu/main/wifi_file_store.c | ee10c01f3be705e5a434d24104c688d2496a81a1 | Path validation, transactional temporary-file publication, no overwrite |
| mcu/main/wifi_files.html | 3e21dffab2874177d5c892c21e16d9fb3840a761 | Existing browser UX |
| mcu/main/wifi_network.c | 2312e24553df59f85c2e71ec2025807b082542bb | Existing station network state machine |
| mcu/tools/chromagic_wifi.py | 797905b81e5508c74ebc6e9332e7ad276cd88f94 | Existing HTTP client |
| mcu/main/cart_store.c | 4030a6ba0ee5830ce896cf8df093770dc325d678 | Separate raw flash MBC5 game-cart support |
| installer/cartridge.py | 1b72b0dfd1afa2057115a7bfc7374c13cea5fa5d | Raw 64KiB flash image block layout, MAGICTRICKCART02 directory |
| README.md | 50929588f06a30c5d737b52b6f1295e0f965ff18 | Upstream feature/hardware claims, build/recovery cautions |
| docs/recovery.md | e19763d2f8ccbf3f45be97af9abdfc54e691427a | Upstream recovery procedures, not owner-qualified here |

- Source evidence: wifi_files.c lines 238–245 joins every filesystem request to SDCARD_MOUNT_POINT; lines 315–349 list and read normal files there; lines 647–670 claim an exclusive PC-backup wireless lease, mount with SDCard_MountPhysical and start the radio in station-only setup. No mounted internal SD still permits distinct cart operations; it doesn't expose another hidden SD. Route set lines 628–641 explicitly separates file routes from cart raw read, erase, write, CRC and save-access routes. CartOpen lines 465–473 calls CartStore_FlashBegin; the flash driver and cartridge image format do not provide a Kaico FAT sector operation. Merely using the raw cart open/read endpoint is not an approved diagnostic.
- Files service off at boot; original code starts with an OSD action and handles exclusive USB/PC mode. Lines 736–747 refuse NES/Lynx cores; user must not initiate transfer in active save/another core. Persisting selected network credentials creates NVS writes, and starting the transfer may save current gameplay. These are physical changes, outside the present gate.
- Security: actual plain HTTP (HTTPConnection in Python client, ESP HTTP server in C), six-character on-device access code and session token in X-ChroMagic-Token, failed pairing cooldown, Origin/Host checks, bounded path decoding, no double decode, no overwrite. These protections **do not encrypt credentials/tokens or file contents**. For future authorized bench test use isolated trusted network; don't expose to internet, don't supply live credentials or saves to fixture harness. For integration reuse handlers/UI ideas while retaining explicit capability restrictions and separate security audit.
- Browser staging or loading of .sms and .nes onto the internal SD is different from executing the files on normal stock GB firmware or storing them on a Kaico. Core switching requires modified FPGA/MCU. A GB-only cartridge menu does not become a NES/SMS loader automatically.

### Local evidence

Replayed the exact existing tests from clean staged sources, using all manifest Git blob identities. [Receipt](../evidence/CHR-R12_WIFI_HOST.txt), [runner](../tools/chr_r12_wifi_host.sh), [Magic input manifest](../tools/magic-beta17-blobs.txt). Original C/Python/JS tests and implementation were unchanged; upstream ESP/RTOS stubs used, plus a host-only header forward declaring two unused LVGL opaque types, and executable section garbage collection. cJSON.c/h from ESP-IDF v5.3's cJSON submodule commit acc76239bee01d8e9c858ae2cab296704e52d916 (both blobs in manifest). Not full ESP-IDF target build or GUI tests. The shell requires GCC, git, Python 3, Node, and pinned source text staged in directories; no network download in runner. It copies only manifest-listed verified files to disposable tempdir and removes that tempdir on exit. No upstream code or proprietary payload redistributed here.

| Upstream test | Result | Actual scope |
|---|---|---|
| wifi_file_store_test.c | PASS | Path traversal/decoding, upload, collision, partial/cancel cleanup, empty files in host scratch |
| wifi_agent_test.py | 2 passed | Existing CLI loopback fake HTTP server; synthetic binary 262,400-byte round-trip |
| wifi_page_test.js | PASS | Existing embedded JS under DOM/XHR doubles; session, folder rejection, queue, skip/retry, timeout/expiry and partial failure |
| wifi_network_test.c | PASS | Simulated station setup, scan/join, disconnect, retry, credential selection/forget and startup cleanup |
| wifi_credentials_test.c | PASS | Simulated bounded record validation, atomic record, version/corruption refusal, errors and forget |
| wifi_http_test.c | PASS | Existing C handlers against fake HTTP: auth/Host/Origin, 8,193-byte binary round-trip, 150-entry listing, traversal, interruption/collision/cancel, mkdir; mocked raw-cart responses |

These groups qualify software behavior on host fixture, **not** device throughput, no actual ROM transfer, boot, cart detection, on-device directory listing, data recovery or radio connection proven. The HTTP test deliberately produces expected error messages; final assertions pass. Actual runtime raw cartridge programming was not exercised.

## Shiny Relay X7 wireless implementation exists

[twodayslate/shinyrelay commit f38b41dc689741e7a51eb4917077999e754c0600](https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600). This fork's [docs/everdrive-destinations.md](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-destinations.md) Git blob 745af3a2cfe0b6a0813a1bf5978416bb8dd7579e, explicitly identifies the integrated AirDrop/local Wi-Fi and wireless Download X7 feature as simulated, not installed/qualified physically. Prior USB bridge report describes small-file physical creation/readback on official X7, not Kaico; see existing CHR-R12 Shiny Relay X7 reuse report.

- Implementation source: mcu/components/nw/cartflash/cf_x7.c blob 63cd6c1d50ba87098174ef5013192c554f7885b2 and cf_x7_fs.c blob 2b1134d93bccb0908b6e65968520c01bfa1dcb29. X7-specific bridge and planner: 512-byte sectors, SDHC/SDXC, one MBR FAT32 partition, two matching FATs, Games and GBCSYS/SAVE directories. Raw GB/GBC payloads ≤4 MiB total and save ≤128 KiB. This is real filesystem creation code, not a generic Wi-Fi-to-SD adapter for any cart.
- Entire receive is staged before writes, payload hash revalidated; 128KiB SRAM is captured twice and backup stored in MCU flash, planner audits filesystem and builds in-memory overlay, records metadata undo data plus NVS write intent, reads back each submitted changed sector, refuses further operations if unfinished. Recovery is manual; no atomic filesystem guarantee or hardware power-cut validation. This writer cannot be made safe on a different cart by selecting its name in an offer. No saves involved in Pixsel's first diagnostic.
- Actual existing receive/controller state-machine test **333 pass, 0 failed**, including X7 destination parser, cancellation, expiry, receive/download retry, staged installation, battery/FPGA gates, backup, report and catalogue mode. The [four exact source blobs](../tools/shiny-x7-blobs.txt) were compiled in the same fresh local runner; evidence GCC reports missing struct initializer and test-buffer snprintf possible truncations, not test failures. This reproduces only controller state-machine software tests. Runtime X7 write-controller/FatFs and native SM83 bridge tests remain separate; no claim that they ran here. Parent workstream has independently recovered other Shiny host tests. Reuse proven code where license permits; upstream notices and component GPL/other obligations must be retained if incorporated.

## Kaico — automatic detection, catalogue and transfer must fail closed for now

Owner's device photo identifies KY Technology, CPLD/BIOS/OS 1, GBC, 16 December 2016 assembly date. [Kaico's manufacturer product page](https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart) and [manufacturer guidance](https://www.kaicolabs.com/blogs/news/gb-gbc-flashmaster) describe a microSD menu for GB/GBC, cards up to 32GB, not external host SD protocol or NES/SMS native compatibility. Targeted search for Kaico/Flashmaster/EDGB/KY SD driver and candidate register-window evidence found no verified, exact source for owner's cart. This is not proof none exists. Shared branding or visuals do not establish hardware revision.

Existing work is stronger than guessing a driver:
- R06–R10 vendor archive and static dataflow: exact vendor archive SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; extracted vendor OS SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. R10 owner equivalence still unverified; 19,057 instruction starts and narrow flow origins tested. BE00/BE80/BF00/BF80 window and polling-like motifs are **not** mapper/SD protocol. No strict transfer/poll/data triad, sectors, framing, CRC, or actual operation semantics proven. X7 SD addresses not resolved. No need to re-reverse-engineer already recorded static work.
- R07 and R11 recovered exact X7/EZ-Flash Jr profiles, from VGM_player d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff and TXTReaderGB b473b93aa8e83988a23dc35e83aa2093d51cf00b. Their Petit FatFs and diskio files are the same after newline normalization. Driver source does not establish Kaico profile. Some older clone hardware was reportedly unsuccessful in TXTReaderGB. X7 driver has unbounded busy polling, invalid cache risk and discarded CRC; copying it onto Kaico blindly is unsound.
- R11 pff.c Git blob c581a5bdeee88d790c5b26ec79ac6b88b3dc39f5 already gives mount/list/open/seek/read at exact upstream TXTReaderGB revision. Includes FAT32/8.3 names; writing disabled. Four fixture test groups passed local and CI at R11 (GitHub run 52150587781), exact read and seek across fragmented 1,103-byte chain, fail on injected disk fault; generic UI may not ignore partial/error data. It is unnecessary to create another FAT implementation.
- Reuse R02/R06/R09 bounded double-read validations and exact inherited safety gates before PFF. An automatic scanner needs immutable, qualified hardware presence/revision identification, bounded read transport, exclusive ownership/session check, consistency and capacity limits, immediate failure on uncertainty, native state restoration proven before execution. Physical identification which would change mapper or issue command sequences is not passive. Current owner photo is manual evidence only. Header/MBC alone identifies advertised game, not microSD controller, and should not enable X7 code. USB device enumeration is not cart identification.
- Conservative automatic profile contract (proposed): report no cart or unknown/unsupported without mounting or reading live media; only exact independently qualified profile can expose a sector-read provider. Start with a synthetic known identity and sector fixture, list root names/sizes via existing PFF and classify extension as metadata only. If identity is unknown or mismatched, transport fails, geometry invalid or duplicate/corrupt sectors detected, return explicit error, never an empty success. A listed .sms/.nes filename is not proof it will boot. Keep save files outside catalogue filtering; no automatic opening/programming. No write capability in initial list interface, no raw mapper command interface.
- Later candidate hardware qualification requires exact owner hardware/OS identity and vendor/author evidence or safely derived semantics, known recovery path, disposable data media, separately approved first hardware operation (even SD initialization may use physical control-register writes), verified repeated sector reads, no live SRAM changes, and normal native menu/gameplay exit preservation. No soldering or device flash is required/proposed here. If no qualified transport can be established, externally inspecting a separate read-only backup is a conservative alternative only after owner approval; don't mount live media now.

## Reproduction

From the directory containing the report/tools/evidence structure:

    tools/chr_r12_wifi_host.sh /path/to/exact-magic-source /path/to/exact-shiny-source

Stage source text only using exact commit + manifest paths, not release downloads/installers; cJSON files must be staged relative to Magic source at cjson/cJSON.c and cjson/cJSON.h from the separately pinned commit. SHA-1 canonical Git blob identity checked for each input; receipts contain complete identities. No devices, Wi-Fi credential setup, downloads, real media path or prebuilt firmware in runner. Existing test tool for R11's filesystem remains unchanged and can be independently rerun. The ROM diagnostic agent's original GB/GBC, SMS, NES fixtures and emulation receipts are separate from this host transfer test.

**STOP: no physical transfer, cartridge access, firmware flash, live-save changes, or blind detection operations.**
