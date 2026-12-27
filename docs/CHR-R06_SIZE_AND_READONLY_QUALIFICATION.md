# CHR-R06 — Compiler size, lossless asset inventory, safe telemetry and read-only FAT32 qualification
**Date:** 2026-12-27. **Status:** research-only, no deployment approval.

## Custody
Parent baseline: CHR-R05 commit `4150e1d6271dcf68daf9b85c2524f1bc5ee23e1e`.
R06 matrix source: `20ce40c8e53fe8ed4dd0a43e14a76e3e2d7f6577`. R06 host models and Kaico inventory source: `b5b719c366dd645c6b97677b757f5b3475b04ca0`. Branch `dev/chr-r06`; default branch unchanged.
No attached device in hosted workflows. No COM port opened, no pairing, no flash, no physical cart/SD writes, no live save changes, no recovery experiment. No ready-to-flash artifact distributed. Original feature baseline retained; all deferred roadmap items remain in scope. Existing R02 verified-sector model and R04/R05 input and transport policy reused.

## Hosted MCU qualification
- ModRetro MCU source: https://github.com/ModRetro/oss-chromatic-console-mcu/tree/63ed3b62b16768ad2415c9e3b865b438ca40fcc6
- ESP-IDF v5.3 commit: `e0991facf5ecb362af6aac1fae972139eb38d2e4`; container digest `sha256:89df2532b2f5df278a8cca6a06358f6e615628aabeb0f7e639e27646a23208d7`.
- Historical component-manager candidate 2.0.0, pinned wheel SHA256 `d35e77e44533e7814d7d23645c61107c00810c4ff94ce6edefb5b657f84654d6`. Original IDF constraint check explicitly disabled only in disposable container to allow candidate dependencies; pip check passed. Not claimed to be ModRetro's exact original tool environment.
- Original lock SHA256 `f82d0aa8d5404d1cd3042cb569bdaf8a6e3638cf7e23951252bdd8b0f7ef2f08` verified before/after. LVGL content hash `d7c1ac037ae6e85d94897f807d6e7ba0946a83e720074fc95a4f6241da9f9f53` verified twice per build.
- Unchanged partition-table SHA256 `7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820`. Factory app capacity 1,048,576 bytes.
- Stock sdkconfig.defaults blob `7a4e1bd481283925e53a2eaec567bc68a0e947e2`; IDF compiler Kconfig blob `eff82a469150aea15d0cfa88fefe32a103c25ae0`. Stock uses -Og. R06 selects -Os in sdkconfig.defaults only, assertions retained. BLE profile inherited R05B (peripheral + broadcaster, one connection/bond, one HID instance/report, no central/observer, legacy and secure-connection security enabled, error logging retained). The added research component is link-only, no direct calls to its six-symbol-verified link root. No production runtime wired.
- Actual compile_commands.json verified selected flags in main, button, LVGL, and BLE adapter when included.

| Profile | App bytes | Remaining bytes | Static DRAM used / remaining | Static IRAM used / remaining | Result |
|---|---:|---:|---:|---:|---|
| Stock -Og | 781072 | 267504 | 97992 / 82744 | 71478 / 59594 | PASS |
| Stock -Os | 729520 | 319056 | 97600 / 83136 | 62214 / 68858 | PASS |
| R05B prior -Og | 1109824 | -61248 | 119836 / 4744 | 111110 / 19962 | Prior overflow |
| R06 BLE -Os | 1037136 | 11440 | 119440 / 5140 | 101766 / 29306 | PASS |

Stock size improvement 51,552 bytes; BLE size improvement against R05B 72,688 bytes; BLE overhead vs equivalent -Os stock 307,616 bytes. These are real hosted build results, not physical firmware qualification. Static DRAM remainder is linker-accounted, not guaranteed dynamic heap; 5,140 bytes margin is a critical blocker for runtime integration. Compiler optimization could change timing. Native gameplay, UVC, recovery, performance, BLE lifecycle, and runtime memory are untested. Original screen photographs reported MCU v0.13.8 / FPGA v18.14 / aggregate FW v4.6; this source build is not proven identical to installed binary.
- CI run: https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52138694741
- Jobs (stock-debug, stock-size, ble-size): 161222265182, 161222264848, 161222265124, all successful.
- App SHA256 values in selected log excerpts. SDK build printed example flash commands automatically; no such commands executed.
- Reproduce using the pinned workflow and profile matrix; no attached devices, no generated binary installation.

## Lossless asset research: actual ELF bytes, no image modification
All three builds had 23/23 linked LVGL image maps. Exact combined original-image digest `892a49b513627d8a62b964d10f83360f3832d9f8bdd15e7b3e71c6f6f9fb44b3` identical for all three profiles. Each encoding verified by byte-exact roundtrip including original chroma-key values. Only aggregate sizes, symbol names, dimensions and hashes retained, no image payload distributed.

| Encoding (choose raw when smaller) | Model bytes | Gross reduction |
|---|---:|---:|
| Original raw | 226639 | 0 |
| Per-row palette indices | 60113 | 166526 |
| Per-row RLE | 41679 | 184960 |
| zlib | 5721 | 220918 |

These are actual offline encoded-size estimates using conservative metadata, not measured final firmware savings. No renderer or decoder integrated; no linked savings, runtime CPU/RAM, decoding framework overhead or alignment measured. RLE row offsets (4 bytes per row plus terminal offset) and 12-byte header allow bounded row-at-a-time reconstruction; palette has 12-byte header and per-row bit packing. zlib has 12-byte header but decoding strategy/memory costs unknown. R07 should first qualify a bounded row decoder and exact UI rendering in host tests, then compile and inspect maps; no artwork loss or removal approved. Do not count projected flash savings toward an active runtime budget until actual link tests.

## Outbound BLE input supervisor (offline)
Source `research/chr_r06_telemetry/`. Reuses R04 report encoder and R05 transport policy. GCC 14.2 with undefined-behavior sanitizer: all 31 incomplete prerequisite bit combinations, 1,025 raw input cases, neutral-first, single in-flight request, wrong epoch/ticket, invalid atomicity, timeout/clock regression, send failure, stop/drain, disconnect and stale sample tests PASS.
Requires explicit opt-in, authorized peer, qualified correlated sample route, atomic input, power lease; these are external proofs, not yet delivered by the stock FPGA protocol. Synthetic 30 ms sample deadline is an experiment, not calibrated hardware timing. Neutral required at start; shutdown waits for independent receiver confirmation, and lost-link needs proven receiver fail-neutral before releasing. Mock sink acceptance is not proof of BlueRetro receipt. New epoch required for restart. No real transport calls or connection; not integrated into measured firmware.
Reproduce from branch root:
```sh
cc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined \
 -Iresearch/chr_r04_pad -Iresearch/chr_r05_hid \
 research/chr_r04_pad/pad.c research/chr_r05_hid/tx_policy.c \
 research/chr_r06_telemetry/supervisor.c research/chr_r06_telemetry/test_supervisor.c \
 -o /tmp/chr-r06-supervisor
/tmp/chr-r06-supervisor
```

## Read-only FAT32 fixture model
`diagnostics/chr_r06_fat32_model.py` reuses R02 verified paired-sector fixture interface, prior blob `da8eac5464045d567eb357b7cca957a5a587e943`, exact SHA256 `ea4de4badaa48390fcdde8d0c12b0c7e4566dfaf8a29eb1e3bbdc862cd13459d`.
15/15 synthetic tests PASS. One FAT32 MBR partition or explicit superfloppy; 512-byte sectors; mirrored FATs; bounded root traversal; 8.3 aliases only; skip long-name entries, deleted records and volume labels. Reject inconsistent paired reads, geometry, malformed and duplicate names, FAT disagreement, out-of-range sectors, invalid links, loops, read/cluster budget. No mounting, block-device access, actual SD/register commands, file contents, writes or LFN reconstruction.
Reproduce: `python3 diagnostics/chr_r06_fat32_model.py`. See host test output.
Underlying KY/Kaico and EverDrive X7 physical mapper/SD protocol still unqualified. Never assume shared register maps.

## Official Kaico archive qualification (metadata only)
User's existing Flashmaster Pro shows KY Technology, copyright 2014–2019; CPLD/BIOS/OS each 1; GBC; assembly date 16.12.2016. This is user photo evidence, not firmware identity confirmation.
Vendor downloads page: https://www.kaicolabs.com/pages/downloads
Vendor archive URL: https://cdn.shopify.com/s/files/1/1018/0254/1385/files/Kaico-GB-GBC-Flash-Cart-Firmware.zip?v=1787406842
Hosted data-only inventory run https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52139242683 (job 161224034768) PASS.
Archive 25,753 bytes, SHA256 `c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455`.
16 entries; `EDGB/GBOS.GB` 32,768 bytes, CRC32 1fb0f992, SHA256 `a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae`, 148-byte text file, `EDGB/SAVE/` with 12 existing .srm files (32,768 bytes each). Archive not extracted to disk or executed; no save or firmware payload republished. This proves vendor distribution path and file identity only, not mapping, metadata version, equivalence to user's cart, recovery procedure or compatibility. **Do not install the archive onto the user's SD**, especially as it includes existing save filenames. Next qualify source/driver register map and compare exact OS hash from an independently backed-up user card if needed, with explicit read-only precautions.
No requirement for X7 to be present for the offline stages; X7 remains distinct qualification target.

## R07 and hardware gates
1. Bounded lossless row decoder, byte equality and malformed data tests, calculate real linked flash and static RAM cost; hardware drawing and performance still gated.
2. Continue existing EverDrive driver and Kaico OS/protocol investigation; no blind cartridge bus command probing. Validate transport and capacity before any actual read-only sector command; require stable duplicate read and no write path, disposable media for future separately approved hardware tests.
3. Prove FPGA telemetry correlation/atomicity, power and receiver neutral gates; qualify stock ESP32 runtime memory without relying on flash savings. Prioritize unmodified BlueRetro receiving BLE HID, not Bluetooth keyboard/controller host modes yet. No change to BlueRetro firmware.
4. Recovery and full gameplay/cartridge/save regression plan remain mandatory before asking for any flash or active device test. Do not claim system functions on real hardware beyond earlier Windows device enumeration and user photo observations.
