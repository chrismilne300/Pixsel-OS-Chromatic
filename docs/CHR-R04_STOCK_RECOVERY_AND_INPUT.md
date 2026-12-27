# CHR-R04 — Strict stock build, official recovery inventory and native input research

27 December 2026. Branch dev/chr-r04 based on CHR-R03 receipt cd86ccc05243c4bb552b2227df1714815652546d. All execution was in disposable hosted CI or Linux host mocks. No physical device operations, writes, save access or pairing.

## Gates

| Gate | Result | Scope |
|---|---|---|
| MCU stock source build with original lock and LVGL directory integrity | PASS | Strict source/dependency build; not byte-equivalent to published MCU application. |
| Official MCU v4.6 and FPGA v18.14 public assets | PASS | Actual downloads and checksums independently matched GitHub asset digests; not installed firmware readback or recovery execution. |
| Official published MCU app vs strict source app | DIFFERENT | Same factory app size, different SHA-256. Do not substitute source build for official recovery. |
| Existing ModRetro button route | Source-confirmed | 5 host scenarios, three stale-release risks reproduced with original button.c and modelled consumer; no physical test. |
| Outbound generic PAD codec | PASS | Exhaustive 1,024 physical-status combinations + lifecycle assertions, compiled C/UBSan; no Bluetooth transport. |
| Original pySerial Windows backend | 4/4 mocked setting combinations | Actual backend invokes read+write open and SetCommState even if DTR/RTS disabled; not Windows driver or USB-plane capture. |
| Kaico SPI/register mapping, FPGA synthesis, physical recovery, pairing and SD filesystem | OPEN | No hardware access. |

Receipts: [host tests](../evidence/CHR-R04_HOST_TESTS.txt), [CI excerpts](../evidence/CHR-R04_CI_EXCERPTS.txt).

## Stock dependency gate closed

Official ModRetro MCU revision 63ed3b62b16768ad2415c9e3b865b438ca40fcc6, v4.6, MCU 0.13.8. ESP-IDF v5.3 revision e0991facf5ecb362af6aac1fae972139eb38d2e4 and exact observed R03 image digest espressif/idf@sha256:89df2532b2f5df278a8cca6a06358f6e615628aabeb0f7e639e27646a23208d7.

R03 container initially has idf-component-manager 1.5.3; lock format 1.0.0 caused R03 to recreate released lock format 2.0.0. Espressif documents the schema mismatch: https://docs.espressif.com/projects/idf-component-manager/en/latest/reference/dependencies_lock.html. Candidate 2.0.0 selected because that release implements format 2.0.0; exact manufacturer tool version not disclosed. Verified the historical PyPI wheel SHA256 d35e77e44533e7814d7d23645c61107c00810c4ff94ce6edefb5b657f84654d6 against https://pypi.org/project/idf-component-manager/2.0.0/; pydantic 2.9.2, pydantic-settings 2.5.2. Candidate package versions captured by pip freeze; jsonref 1.1.0 installed as transitive dependency. SDK's version-constraints check was intentionally disabled in this disposable environment only (documented SDK option); pip check passed and original SDK/source/lock/content gates were kept strict. Future reproducibility should pin all candidate packages, including transitive packages and hashes, not claim the environment exactly matches ModRetro's private production build.

Hosted CI passed:
- Released lock SHA256 f82d0aa8d5404d1cd3042cb569bdaf8a6e3638cf7e23951252bdd8b0f7ef2f08 before reconfigure and after build.
- LVGL 8.4.0 directory and marker verified against released lock component hash d7c1ac037ae6e85d94897f807d6e7ba0946a83e720074fc95a4f6241da9f9f53, using upstream manager hash calculation, twice.
- Tracked source tree clean; no edit to MCU source or partition layout.
- Factory application binary 781,072 bytes (0xBEB10), 267,504 bytes (26% reported) remaining in 1 MiB factory partition. Image size report 780,960 bytes including no padding. App SHA256 71c844e2d5c6fe0f9f92945f2d6e686ebd3f10e6193224124b8f76aa7a30b5fc.
- Source build receipt: https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52134492338, job 161208774266. Build commit 7ec10f8e9bdaac3fd00e12fd4753c541e87cd2c9. No firmware binaries uploaded; temporary container discarded.

## Official stock recovery evidence, not a recovery attempt

Actual public GitHub release metadata query, exact Git tag checks, downloaded named assets as data only, compared SHA256 to API digest, no installer execution. Full official release hashes:
| Role | Official tag/commit | Asset | Bytes | SHA256 |
|---|---|---|---:|---|
| MCU | v4.6 / 63ed3b62b16768ad2415c9e3b865b438ca40fcc6 | merged-flash_117777e.bin | 846608 | d65884c9f73c1d26d9ffeffe12808e7495b1058e6cb643fab76e4fcc5bf80d77 |
| FPGA | v18.14 / a01aa375147943cbcd4a41f41585220d55e0c28a | V18_14_14d4d7ba30da12477dd8f0af739b6e5ef7653805.fs | 7465794 | 3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde |

Official sources:
- https://github.com/ModRetro/oss-chromatic-console-mcu/releases/tag/v4.6 (release ID 407248456, asset ID 622961532)
- https://github.com/ModRetro/oss-chromatic-console-fpga/releases/tag/v18.14 (release ID 404179086, asset ID 613924213)
- https://support.modretro.com/en_us/chromatic-firmware-updater-ryhoYnzCx: official updater fetches latest release and attempts device detection; not a guarantee of exact version rollback, non-destructive detection, or board-specific recovery.
- https://modretro.com/pages/eula: respect official updater authorization features and restrictions. No activation circumvention, beta/preview access workaround, third-party updater or Cart Clinic use.

Actual receipt https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52135088908, job 161210671978. Assets were not republished. Pin their official URLs and digests; do not use filename suffix as public source commit ID.

Data-only comparison https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52135263348, job 161211240878: parsed released merged image partition table, confirmed NVS offset 0x9000 size 0x6000, PHY init offset 0xf000 size 0x1000, factory offset 0x10000 size 0x100000. Released factory app tail 781,072 bytes SHA256 9ca2e493a0ce9f528e941a165460312d7b48a21e52c02e40614180081a9f1c3b; strict build app SHA256 71c844e2d5c6fe0f9f92945f2d6e686ebd3f10e6193224124b8f76aa7a30b5fc. DIFFERENT. Exact binary differences and cause not established, so avoid binary-equivalence claim even though source/dependencies now build. No physical readback performed; owner photos establish version labels only.

Recovery prerequisites before any hardware experiment: retain verified release hashes and supported vendor path; identify exact board revision and compatible package, establish device-state/settings preservation and recovery if MCU or FPGA image fails; avoid any updater/cart operation with Kaico or X7 installed; assess direct official recovery with vendor support where exact version/how to recover not documented. No actual flash, driver installation or recovery authorized. FPGA build remains dependent on licensed Gowin 1.9.12.03 and recursive submodules; not available in current host. Do not infer that public release availability means recovery is proven.

## Bluetooth — reuse of actual stock input route

Pinned MCU: main/fpga_tx.c blob 31fbc20a6e14b282a2a46d357e7dd039cc194873 lines 61, 102–108, 146–151 and 235–237; components/button/button.c blob 0f62a1c097a2fb4bc461798b49a1c9b828bab3be lines 133–173; components/button/button.h blob cadfa6300bca53bd6de5c53bd4c610c629a94127; main/fpga_rx.c blob 429026fc2dd709b00ade2a3d61128fe4709b753a lines 334–345. Stock MCU has an internal software button route; it is not a safe general-purpose controller transport as-is. No stock console commands will be sent to user hardware.

Pinned FPGA: esp32t/src/rtl/BSP/system_monitor.sv blob 3a4dd41a200936095a87cae98665438868d4e175 lines 138–172, 191–193, 469–481, 492–501; esp32t/src/top.v blob fa60189ec47c85caad67815f07bdb326cfab59cf lines 594–606, 796–818. System monitor stores MCU button bits; core ORs native button debounced signals with MCU injected gameplay bits. Physical button status is returned from system monitor (not a continuous stream in gameplay: channel condition uses menu visibility or a request). There is an existing request path in FPGA; no stock MCU poller for closed-menu controller output was established. MCU receive handler currently also changes OSD visibility based on the button reply. Do not reuse that handler unmodified for streaming physical snapshots. Establish cadence, distinguish requested gameplay status from OSD events and keep native gameplay unaffected.

Original button.c compiled unedited with exact hash-verified header against local mock mutex, queues and OSD. Host event-bit consumer model is based on original fpga_tx one-dequeue-per-event behavior and FPGA latch retention. Actual run reproduced:
1. Coalesced event notification: press then neutral before consume leaves release stranded and latch held.
2. Full ten-entry queue rejects new neutral report; source queue callback not invoked on failure.
3. Game-to-OSD visibility change: subsequent neutral release routed locally and not to FPGA latch.
Paced press/release and local OSD action/menu forwarding assertions also passed. This is not real FreeRTOS scheduling or FPGA testing. Fix must use a reliable latest-state/release path (or bounded acknowledged state transport) plus an independent fail-neutral timeout if MCU can stop; never assume an MCU disconnect callback alone can clear an FPGA latch. Isolate OSD/native gameplay and input provenance.

Outbound first priority remains Chromatic as controller / stock BlueRetro as host, not inbound controller as host. Portable C codec in research/chr_r04_pad is the first small deterministic report stage, separate from MCU project, not an installable firmware. It follows R03 recovered Lab18N three-byte ID1 gamepad descriptor; bit assignments A/B/Select/Start map to generic buttons 1–4, no proprietary controller impersonation. D-pad -> signed X/Y -127,0,+127; opposing direction cancels; unused buttons 5–8 always zero. This numbering and provisional 100ms freshness timeout are research decisions, not user-approved final mapping or proven latency. It requires explicit enable and subscription, fresh status after connect, rejects illegal masks/time regressions relative to current fresh sample, neutral on local disconnect/timeout/menu state. Cannot send a neutral report over a dead radio link; actual BlueRetro disconnect behavior and security/CCC/pairing tests remain required.

Tested all 1024 values of 10-bit physical status and lifecycle examples with host GCC 14.2.0 / UBSan. Test does not call actual bt API, publish a GATT service, poll FPGA, route input, modify stock ESP32 or prove radio pairing. Next: match the verified Lab18N descriptor and actual stock BlueRetro transport, implement isolated ESP HID callback/transport against pinned SDK, measure incremental size and RAM against stock (267,504 byte flash headroom; not a promise of feasibility), and qualify snapshot cadence and release safety before physical authorization. Separate later inbound HID host/controller/keyboard design must not use unsafe stock queue as production route.

## USB communication — original Windows host backend mock

pySerial v3.5 serial/serialwin32.py blob e7da929ada8351455941808f0c801123c6623c52, serial/serialutil.py blob 789219e93d389486ed08e460942c82500469ee45. Repro imports hash-verified original Python sources with fake Win32 module (no actual DLL/function/serial import). Fake endpoint name MOCK_ONLY; all four DTR/RTS configurations including both false exercised actual open/close code. Each requests a read+write handle, calls SetCommState with configured control flags, and purges buffers; no WriteFile invoked. This establishes library-level API calls, not physical SET_CONTROL_LINE_STATE transactions or Windows driver semantics. Do not assume setting both false renders opening safe. The host has no qualified Windows stack, QEMU USB or Linux dummy_hcd test endpoint; actual trace recorder/endpoint capture remains open. Keep CHR-USB-01 PnP-only gate; no COM5 open.

## Kaico SD-access boundary and architecture

Owner Kaico CPLD1/BIOS1/OS1, GBC and 2016-12-16 assembly date per CHR-R02B. Dealer describes SD-based game selection, not register/API documentation (https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart). R04 search found no validated revision-specific SPI/mapper map; KY reports about different carts are hypothesis only. No Krikzz OS updates or X7 protocol attempts. Important architecture: pinned FPGA top.v lines 539–572 and 608–615 routes physical cart bus through cartridge_interface and emulator core. cartridge_interface.v blob 3c57ff59b16706f2a5bf4474582ebc7b3d554170 controls power, direction, OE, reset isolation and timing; stock MCU QSPI is display/OSD (main/main.c lines 114–141, 269–298), not a demonstrated SD connection. Cannot simply present Kaico microSD as USB drive with stock COM endpoint. A later FPGA cart-ownership path or cart-native diagnostic is an engineering hypothesis, not a qualified capability. Any mapper-control writes, even for a sector read, are prohibited at current gate. Reuse R02 sector/cache work only behind validated separate transports. Next obtain vendor protocol docs or owner-provided **existing backup** of the exact stock Kaico OS file for offline static investigation; don't request live saves, ROM collection or storage writes. Actual owner card not read.

Shiny Relay, ChroMagic and remaining baseline features remain in scope unchanged. No unnecessary functionality duplication.

## Offline reproduction commands
Run from research checkout with hash-matching sources provided, not connected devices:
```sh
python3 diagnostics/chr_r04_input_queue_repro.py /path/to/pinned-source-root
python3 diagnostics/chr_r04_pyserial_win32_repro.py /path/to/pyserial-v3.5
cc -std=c11 -Wall -Wextra -Werror -O2 -fsanitize=undefined -fno-sanitize-recover=all research/chr_r04_pad/pad.c research/chr_r04_pad/test_pad.c -o /tmp/chr-pad
/tmp/chr-pad
```
Source-root for queue reproduction combines MCU components/button/button.c, button.h, main/fpga_tx.c and official FPGA esp32t/src/rtl/BSP/system_monitor.sv from stated commits. Hashes validated before compile. The CI workflows are hosted, read-only checkout, no USB passthrough or programmer, no deployed firmware/artifacts. Release inventory and comparison retrieve data from official public releases only and do not execute it.

STOP: no physical device writes, serial open, radio pairing, drive access, firmware updates, game cartridge manipulation, soldering or saves modified. Main unchanged.
