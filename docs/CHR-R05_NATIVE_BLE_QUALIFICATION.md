# CHR-R05 — Native BLE controller footprint and report qualification

27 December 2026. Research branch dev/chr-r05; parent CHR-R04 ed4a33215ffa159d55cf94f4668bdba93d7ee642. Nothing deployed. Candidate is intentionally uncalled and must not be flashed.

## Scope and existing work

Use Chromatic's ESP32 as a BLE HID peripheral and unmodified BlueRetro as the host. This is distinct from a future inbound controller/keyboard HID host. Reuse Lab18N's actual 41-byte report map (Pixsel Link commit 160356304831a9fb02246b905ebb27b399f21332, Profile.java blob d78794dfa42477afe5940a9aa90da01ef3c7fd5c), R04's existing C report codec and R03's parser harness. SHA256 report map: 207597e6bae300a957f5af3a9eb9e90ec689111e38da8a71bf91c1c6d511dd19. API passes report ID 1 separately from its three-byte value. No spoofed vendor identity; the zero VID/PID and laboratory name are placeholders, not a product or pairing identity. Use BLE NimBLE first because official ESP-IDF v5.3 docs recommend the lower-footprint stack for BLE-only use: https://docs.espressif.com/projects/esp-idf/en/release-v5.3/esp32/api-reference/bluetooth/index.html. Classic Bluetooth remains possible research, not selected or disproven.

### Coherent BlueRetro source correction and repeat

R03 incorrectly called c9327e7a9810b65b1057117f9d1fd1fb53cbafc2 a commit; it is the HID parser file's Git blob ID. The original local files passed the original hash gates, but the revision attribution was incorrect. R05 resolved official darthcloud/BlueRetro master to exact commit e1a9831a875f5313a923160a1379a7ebbfaa2b11, retrieved all four source files at this exact revision, and checked their Git blob IDs and SHA256. Parser and two headers identical to R03, adapter.h differed only in two unrelated feedback return types; reran original harness with coherent, new header hash. No qualification claim for installed adapter firmware.

| Path | Git blob | SHA256 |
|---|---|---|
| main/adapter/hid_parser.c | c9327e7a9810b65b1057117f9d1fd1fb53cbafc2 | 3520ade12578364aafa93416cb53801d500e1aefe6d78c958d7ee9e9ef159b34 |
| main/adapter/hid_parser.h | 6b2dfd36ddb31b877fb0c87481d248a2449947ef | 6258ec7c7efd3bd11617da8f7230dd9f098f75208c09ceb084cf8dea49b08177 |
| main/zephyr/usb_hid.h | 3e08955061e5c7264f40ec118c94b9a978d648d3 | e307055bb1d333f0d4c747c6c429436b130ed42809f5672b134bc6da70191d8c |
| main/adapter/adapter.h | 7319ec3d8896254344a95d9c94f36012c919ee27 | 55fdff0c9b5ddd0a06fea707bbe6960a0ffe1b48bf71ff259cff9ba72b79234b |

Source: https://github.com/darthcloud/BlueRetro/tree/e1a9831a875f5313a923160a1379a7ebbfaa2b11

Actual parser against host stubs accepted generic PAD ID1, 3 bytes, 8 buttons and two signed 8-bit axes (-127..127), correct offsets, no ID2. This does not exercise GATT, bonding, adapter output mappings or calibration in hardware.

### Actual Espressif parser and API source review

Pinned ESP-IDF v5.3 commit e0991facf5ecb362af6aac1fae972139eb38d2e4, esp_hid_common.c blob 364073ed9cb07a103d5625ae2613ccfdc6fc1324, SHA256 af20d5b8e3c571d9aa003fdcee2eb4f164c3c419b0149941be92f1f3c3322af6; esp_hid_common.h blob d3dfc204b8f7948468192b60a81b31e4b3466fdc, SHA256 a0cbb114b903091db9b2f9b7855d2595f479ee8f2f709ba28cf2e6d99dfcba05. Compiled exact parser unchanged against host logging/error stubs and ran 32 parse/free iterations under UBSan. 32/32 passed, usage GAMEPAD, appearance 0x03C4, one three-byte input report, ID1 in report protocol. No target BLE stack invoked by host tests.

- Public esp_hidd.h blob 3e1bfc2c06f3cbec0c34f577ff71518ec6ca299c offers device init/deinit/connect/input APIs, HID events but no explicit successful CCC subscription notification.
- ESP wrapper esp_hidd.c blob 129c7b16a9b6615bbb21f80e2ed9b80cc0dcf89d dispatches input through actual transport callback.
- NimBLE implementation nimble_hidd.c blob dc37302e05f24e781fbfac820d940828ffbc2134 lines 350–390 checks connected, reads current protocol mode, looks up report ID, allocates mbuf and writes the local ATT attribute. ESP_OK is local acceptance, not proof that a particular peer received, consumed or calibrated on the report. Code asserts report presence and mbuf allocation; runtime must explicitly gate report-mode and handle safe resource failure, not assume all API errors are recoverable.
- Lines 464–520 GAP listener handles connect/disconnect only; connect status and connection lookup require scrutiny, not unconditional authorization. Lines 624–626 sync emits start, not peer authorization. Lines 635–709 configures service and callback. Source https://github.com/espressif/esp-idf/blob/e0991facf5ecb362af6aac1fae972139eb38d2e4/components/esp_hid/src/nimble_hidd.c
- Need additional verified per-peer GAP security, exact Input Report characteristic CCCD, Report Protocol state, suspend/resume and transmit/delivery or documented ordering proof. Separate explicit enable/selection, no auto-pair with arbitrary devices; preserve existing NVS, do not copy demo's erase fallback, automatic confirmation, bond eviction or automatic advertising. No independent runtime event-gate implementation exists yet.
- Official ESP-IDF programming sequence requires initialization of controller/host, host configuration, application services, then the NimBLE host task. Link root only references selected init/deinit/parse/report APIs; no runtime sequence or GAP config, host task entry, advertising or pairing is included. Full runtime resource demand can exceed this candidate measurement.

### Offline policy gate

New single-owner C policy uses R04 codec unchanged. Requires same explicit session epoch (nonzero), connected, authorized, subscribed. Before accepting a physical sample, local sink must accept neutral. Fresh sample after that barrier required; invalid input and >100ms stale sample produces neutral. Sink failure blocks active reports until successful neutral then another fresh sample. Reconnect/epoch change clears held state, as do authorization/subscription loss. The gate assumes monotonic clock and accurate externally verified flags. No operator-enable path, radio, queues, timing task or peer security is implemented. Revoked authorization/disconnect stops sending; cannot ensure remote release without link. Intentional disable must send neutral *before* deauthorizing while live, or ensure verified BlueRetro fails neutral. Neutral acceptance is not over-air delivery; local test alone does not prove calibration. Provisional mapping (A/B/Select/Start -> buttons 1–4; D-pad -> X/Y) and 100ms freshness inherited from R04, not final settings.

Actual GCC 14.2.0 UBSan tests: eight combinations of readiness flags; first neutral; fresh sample; timeout; malformed sample; active send failure and retry; OSD menu neutral; disconnect; epoch change; authorization revoke. Also reproduced R03 and ESP parser tests. See evidence/CHR-R05_HOST_TESTS.txt.

### Stock input ownership gate (next)

R04 confirmed actual system_monitor.sv returns channel-2 physical snapshot when menu is visible or request pulse. MCU's pinned fpga_rx.c lines 334–345 sends every button reply to Button_Update and changes OSD visibility; polling during gameplay via stock path is NOT safe-qualified. No poll request or byte sent. Design a separate latest-state telemetry tap: qualify parser framing/CRC, only copy validated raw physical state; separate original menu event semantics, timestamp samples monotonically and do not let wireless state feed back into physical snapshots. Scheduler must arbitrate with stock FPGA TX/OSD/USB, bound outstanding requests, avoid collision/coalescing, fail neutral on malformed/late/no reply, prove menu and gameplay unchanged in timing-aware tests. Exact poll rate/latency not known. This is first for outbound pad. Inbound HID/controller/keyboard separately needs R04's reliable FPGA release fix and fail-neutral latch/watchdog; not part of this build.

## Link-only footprint experiment

Pinned stock revision 63ed3b62b16768ad2415c9e3b865b438ca40fcc6, original ESP-IDF v5.3 and R04 lock-aware manager experiment, stock 1MiB partition intact. Candidate adds new disposable component and appends sdkconfig.defaults; no tracked source edit apart from that config; no runtime startup hooks, no physical images, no CI artifact uploaded. Link root is retained using linker -u; it is not a valid initialization sequence, never call it. No actual image is supplied to the user. Changes to Bluetooth compile configuration may affect runtime even without direct calls; boot equivalence is NOT established. The workflow verifies selected config, original lock, LVGL content, stock partition table, linker symbols and no direct caller in disassembly; no indirect-call proof. Track actual result separately.

Build input commit: 75a902feb82a4744a8f55565823c9ceb1cb9da84.
Hosted run: https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52136763006
Job: 161216068906.
Stock reference R04: 781072 app bytes, 267504 bytes remaining in 1048576-byte app partition. Do not equate flash fit to runtime headroom; preserve partition/recovery; if overflow, measure separately rather than repartitioning. Candidate does not include fully functioning HID runtime.

## USB / Kaico

No new device actions in R05. Existing owner-observed COM5 VID 374E PID 0101 MI_02, camera MI_00, programmer GWU2X VID 33AA PID 0120. Do not open COM5, use updater/loader, access programming device or send command; R04 found that even DTR/RTS-disabled serial opens request a read/write handle and apply line settings. Kaico Flashmaster Pro CPLD1/BIOS1/OS1 remains distinct from X7; no verified registers or raw sector transport. Direct SD access via Chromatic is still unproven; existing recovered sector/cache logic remains usable only behind a qualified device-specific transport. If user already has a backup of exact Kaico OS file, accept that one file for offline static analysis; no fresh copy from live card or write request now. All future features remain in R01–R04 baseline.

## Reproduce (offline)

From research checkout with exact sources:
```sh
cc -std=c11 -Wall -Wextra -Werror -O2 -fsanitize=undefined -fno-sanitize-recover=all -Iresearch/chr_r04_pad research/chr_r04_pad/pad.c research/chr_r05_hid/tx_policy.c research/chr_r05_hid/test_tx.c -o /tmp/chr-r05
/tmp/chr-r05
python3 diagnostics/chr_r05_blueretro_repin.py /path/to/pinned-blueretro /path/to/pinned/Profile.java
python3 diagnostics/chr_r05_esp_parser_repro.py /path/to/pinned-idf
```

No soldering, flashing, save changes, pairing, serial port opening or live cartridge access. Main remains unchanged; original recovery has not been demonstrated on physical device.

## Actual R05A result — linked, stock partition size gate FAIL

Hosted workflow completed, exit 2 specifically from stock factory app size check. All source/dependency, component and original partition hash gates passed. ELF linked, binary generated; verified all six intended linked symbols and no direct call found to the link root. Binary discarded by disposable runner; SHA256 0ba9b34fc95dcf69acfc42c4c63d5b01cb51a65a6649eb2e0a019a3af4afd0ca.

| Measurement | Bytes |
|---|---:|
| R04 strict stock binary | 781072 |
| R05A BLE HID link-only binary | 1114288 |
| Increment over stock | 333216 |
| Original factory partition | 1048576 |
| Overflow | 65712 |

This is a real target link and measured blocker, not a deployable firmware. Do not expand the partition, disable security, remove original native functionality, or change recovery layout. Next try R05B peripheral-only settings (disable unused central/observer roles, retain broadcaster and peripheral, one HID service and one report, keep BLE security/legacy and SC, retain error logging); compare exact savings, then investigate per-component footprint rather than removing stock functions. Inbound controller/keyboard later requires central role or a distinct design; reducing roles here is a deliberately bounded experiment, not retirement of roadmap features.

## Additional qualified source findings — board RF and power management

Public FCC filing index for ModRetro Chromatic, FCC ID 2BMRH-ESP32MINI1, lists filings dated 2025-09-24 and 2026-06-22 covering 2.4GHz Wi-Fi and Bluetooth ranges. The 2026 public exhibit metadata identifies UL evaluation report 15949236-E1V2, doc 9407777, for BLE/BT/Wi-Fi. Source https://fccid.io/2BMRHESP32MINI1 and https://fccid.io/2BMRH-ESP32MINI1/Test-Report/15949236-E1V2-FCCISED-Report-BLE-BT-2-4G-wifi-evaluation-report-9407777. Only public metadata was accessible; full test report not inspected, no independent file hash claim. Espressif module datasheet v1.8 identifies ESP32-MINI-1 as a 4MB module with onboard PCB antenna and Classic/LE/Wi-Fi capability: https://documentation.espressif.com/esp32-mini-1_datasheet_en.pdf. This strengthens RF plausibility for the listed hardware, NOT proof of exact owner's board revision, RF operation, pairing, certified use of our development firmware, or native stock wireless functions. Verify board/label without opening the device; use official support information before radio tests. No changes to RF settings, antenna or hardware.

Pinned ModRetro MCU main/pwrmgr.c blob 439241c7a2cab8da332985bbf1fa61af872043bd lines 19–21 define 100ms idle timer; lines 47–54 start static timer; lines 65–98 pause FPGA TX/RX, flush UART, reset buttons, hide OSD, configure GPIO wake and start light sleep; lines 116–130 reset timer and trigger light sleep. main/fpga_rx.c blob 429026fc2dd709b00ade2a3d61128fe4709b753a lines 107–121 pets idle timer on ANY positive UART read before validating messages. Continuous controller telemetry replies within the idle interval would therefore keep resetting idle timer (assuming normal task execution), with potential battery/runtime cost; not measured on hardware. Conversely stock light-sleep sequence can pause poller and clear queued state. Do not simply poll at all times or disable original sleep. Design explicit opt-in session ownership and power transition policy, neutral/release before sleep or disable, verified controller/host disconnect neutral behavior, no residual poller after session end. Account for Bluetooth controller modem sleep requirements and MCU/FPGA task ownership; actual current/power measurements and native stability require separate hardware authorization.

R04 static memory summary recovered from actual stock job 161208774266: DRAM used 97992 of 180736 (82744 remaining), IRAM 71479 of 131072 (59593 remaining); flash code 358174, flash data 294672. These are linker memory-region figures, not actual free heap or app partition capacity. Candidate runtime task stacks, controller reservation and allocation peaks remain unmeasured.

Stock FPGA revision a01aa375147943cbcd4a41f41585220d55e0c28a further review:
- system_monitor_arbiter.sv blob de4a2d39ed870c1e7b474e4b76ed6398b589442e lines 19–43 keeps one pending bit/channel, not a request counter; repeated same-channel requests can coalesce. Lines 46–101 manage channel arbitration, briefly disable UART on closed-menu send completion and interleave button channel. No request identifier or reply acknowledgement beyond channel/frame. Do not infer one distinct response per poll.
- uart_packet_wrapper_tx.sv blob 40677fef1372b75ba68034b07539af037b975e1e lines 45–99 use different wake/padding states for closed-menu transmissions; cannot use open-menu UART latency assumptions. Lines 63–71 and 125–137 serially select current tx_senddata per byte; system_monitor.sv lines 535–548 multiplex live state into separate high/low bytes. No explicit atomic latching of the full button word in these files. Potential mixed menu/button sample at transition is a source-derived risk, not a reproduced bug. Qualify atomic snapshot or conservative menu transition gating before use.
- uart_packet_wrapper_rx.sv blob aca2dbc69b297b19164e48c824f6ae6c737f9db6 verifies CRC before asserting valid, but stock message parser/CRC/mode boundaries and actual cadence need full timing tests. Local host lacks Verilator/Icarus/Yosys, no RTL simulation performed in R05.

## Actual R05B — narrower peripheral profile, remains blocked

Build commit 4bd84153592d7443fdedb4dd04f92debd0e67463; hosted run https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52137474259 job 161218357962. Host tests passed; config verified BLE peripheral/broadcaster, one connection/bond, one HID service/report, central and observer off, error logs, legacy and secure connections enabled. Stock partition hash, original lock and LVGL integrity passed twice. ELF linked, binary generated, all six intended symbols present, no direct call found. Official partition check still failed (exit 2). App SHA256 527f51e17e66e819b3e0955da3b85fa5e42a16dcc525c3371ebfc95600ddffba; binary discarded.

| Measurement | R04 stock | R05A baseline | R05B peripheral-only |
|---|---:|---:|---:|
| Application bytes | 781072 | 1114288 | 1109824 |
| Increment vs stock | 0 | 333216 | 328752 |
| Remaining original partition bytes | 267504 | -65712 | -61248 |
| R05B saving vs R05A | — | — | 4464 |

R05B map analysis with actual installed esp-idf-size 1.5.0 --archives: static DRAM 119836 used, 4744 remaining in this reported region (96.2%); static IRAM 111110 used, 19962 remaining (84.8%). Stock summary reported 97992 DRAM and 71479 IRAM used (R04 formatter differs; compare usage not assumed runtime heap). R05B static usage increases DRAM by 21844 and IRAM by approximately 39631 bytes, with reduced reported DRAM region under Bluetooth config. Runtime heap, stacks, reserved areas, allocation peaks and actual power not qualified. No active radio service included. Static RAM result is a second blocker/risk, not proof of runtime out-of-memory. Exact detailed excerpts in evidence/CHR-R05_CI_EXCERPTS.txt.

Largest relevant R05B per-archive total contributions as reported (static RAM plus mapped flash, not all app-file bytes; not proven reclaimable): libimages.a 226915, liblvgl__lvgl.a 184596, libmbedcrypto.a 86753, libbtdm_app.a 79381, libbt.a 74866, libphy.a 44420, libesp_hid.a 5150. This shows that replacing just HID adapter code cannot remove the full measured deficit; first compare stock/target maps like-for-like, inspect size optimization and compression/representation of original images without changing decoded artwork, assess SDK Bluetooth- and crypto-specific configuration while preserving security and all stock functions. No stock artwork, LVGL functionality, debug/recovery path or settings removed. Link-only target actually requires further space for runtime and diagnostics; minimum 61248 deficit is not a sufficient production savings target. Keep native BlueRetro priority, controller/keyboard and all wider features open, not abandoned; do not proceed to physical deployment.

STOP: physical Chromatic/Kaico and BlueRetro unchanged throughout R05. No further user action required. Request existing Kaico OS backup (if already available) for optional parallel offline analysis only.
