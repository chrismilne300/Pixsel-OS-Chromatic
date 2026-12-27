# CHR-R07 — Lossless MCU image storage and transport qualification

Date 2026-12-27. **Research-only checkpoint. No device access or deployment approval.**
Baseline CHR-R06 `b114bd0c0958e7797ab8740ac5a7c12f8e9d4051`. Branch `dev/chr-r07`, default branch unchanged. Prior R01–R06 custody, recovery and deferred feature scope retained. No physical COM access, mapper commands, BLE advertisements/pairing, flashing, save changes, soldering, or FPGA synthesis/programming.

## 1. Bounded RLE replacement
R06 measured 23 linked image maps, total 226639 bytes. R07 deliberately narrows the experiment to six menu backgrounds (143x106): five RGB565 chroma-keyed plus GBC palette background RGB565+alpha. The other 17 maps are byte-identical stock. No artwork redesign, images copied into repository, or firmware binary published.

Source `research/chr_r07_rle/{rle,adapter}.c`. R7RL format: 12-byte header (magic, LE16 width/height, bpp, reserved), (height+1) LE32 row offsets relative to payload, per-row [run length, exact pixel bytes]. Max dimensions 160x144; 2/3-byte pixels; bounds/offsets/extent validated; complete selected row validated before writing output; malformed/truncated, zero/excess runs, invalid offsets, wrong dimensions, output extent and invalid clipping rejected. No decoder allocation of whole image; LVGL allocates its own line buffer (max 429 bytes for selected assets), and decoder registration allocates a list entry. No new persistent decoder data arena or per-image allocations. Stack usage and dynamic heap on ESP32 remain unmeasured.

Compression generator only accepts source branch whose SHA256 equals the R06 **actual linked ELF map**, checks original image dimension and format, rejects direct map references outside original image folder and source calls to image angle/zoom APIs. No transformations tested. RAW_CHROMA_KEYED / RAW_ALPHA descriptors prevent built-in uncompressed fallback; registered LVGL decoder provides original true colour format and line-read path. Adapter registration after lv_init; no managed LVGL modifications. Verification reconstructs all 23 actual linked ELF maps and checks descriptors, length, pointer, format and original SHA. Exact set SHA256 unchanged:
`892a49b513627d8a62b964d10f83360f3832d9f8bdd15e7b3e71c6f6f9fb44b3`.

| Map | Original | Packed |
|---|---:|---:|
| menu_controls | 30316 | 6767 |
| menu_display | 30316 | 4937 |
| menu_palette | 30316 | 4895 |
| menu_palette_gbc | 45474 | 6380 |
| menu_status | 30316 | 4829 |
| menu_system | 30316 | 4883 |
| Six-map total | 197054 | 32691 |
| All 23 linked maps | 226639 | 62276 |

Gross data savings 164363 bytes. This is real linked map size, not final app saving.

### Genuine test results
- Local GCC 14.2.0 address and undefined behaviour sanitizers: 30 valid RGB565 clipped reads; 36 truncations; 100000 deterministic single-byte mutation trials (includes no-op/valid mutations; do not claim all were rejected); RGB565+alpha preserved, canary and no output on rejected reads assertions pass. Leak detection disabled because local ptrace restriction; no allocation in generic decoder or test.
- Hosted stock-size job repeated same sanitized fixture tests successfully.
- Exact hash-verified managed LVGL 8.4.0 compiled natively with 16-bit unswapped colour, magenta chroma-key, assertions. Actual LVGL image open/read_line: 636 whole rows and 90,948 clipped reads byte-identical to original six stock map fixtures. Actual LVGL software display renderer at 160x144: 24 full-frame comparisons (four per image: onscreen, clipped top/left, clipped bottom/right, opacity/recolour). Every comparison byte-identical; each raw frame differs from blank background, preventing an empty-render false pass. 46,080 bytes per framebuffer, 1,105,920 bytes compared. No image payload exported. This exercises real rendering, not full stock OSD flow, FPGA display bus, hardware timing, rotated/zoomed drawing, or native gameplay. No actual hardware screenshots claimed.

### ESP32 compile/link matrix
Research source revision `6872ae6cc4e0aafabf2db19f1343213ef7521e70`.
Run https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52141198628
Stock job 161230352551; BLE job 161230352725; both successful.
Identical R06 tool constraints and source pins:
- MCU `63ed3b62b16768ad2415c9e3b865b438ca40fcc6`
- IDF v5.3 `e0991facf5ecb362af6aac1fae972139eb38d2e4`, Docker digest `sha256:89df2532b2f5df278a8cca6a06358f6e615628aabeb0f7e639e27646a23208d7`.
- Component manager 2.0.0 historical candidate, pip check, original lock and LVGL content hash before/after. SDK Python version constraints check explicitly disabled only in disposable container; exact ModRetro original build environment not proven. Matrix inherited R06 -Os, assertions on, BLE security and peripheral-only scope retained.
- Partition SHA256 `7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820` unchanged. Tracked source diff exactly six images, images CMake, main registration and sdkconfig.defaults; added research sources confined to disposable image and BLE components.
- BLE root link symbols present, no direct caller found; actual BLE runtime initialization/advertising/pairing absent.

| Profile | R06 size | R07 size | Net saving | Factory partition remaining | Static DRAM used / remaining | Static IRAM used / remaining |
|---|---:|---:|---:|---:|---:|---:|
| Stock -Os | 729520 | 566288 | 163232 | 482288 | 97600 / 83136 | 62214 / 68858 |
| BLE -Os link-only | 1037136 | 873920 | 163216 | 174656 | 119440 / 5140 | 101766 / 29306 |

Stock R07 app SHA256 `f9882cd35a76e6d4e2f74282342bfaf85f9e7649a6c98030cc28babaf2389ba2`.
BLE R07 app SHA256 `dc268e21b0beedfb33e64d1a0e14fc49565c65cff436d2fd2d24978a4ee0ed2f`.
Factory partition 1048576 bytes. Net overhead versus gross savings: stock 1131, BLE 1147 bytes (includes alignment/registration/decoder). Static DRAM and IRAM unchanged from matched R06 profiles. Do NOT equate app slot headroom with heap. R06 archive measurements: libmain.a DRAM/ram_st_total 48601 (includes 46080-byte stock display buffer), LVGL 34014 (142 data + 33872 BSS), BTDM total static RAM 25091 including IRAM, BT total 14448 including IRAM. Preserve full screen DMA lifetime and native UI; no arbitrary reduction of LVGL pool or task stack is approved. Dynamic runtime minimum heap, largest DMA-capable block, stack watermarks, actual UI workload, controller startup and RF coexistence still need qualification.

## 2. Kaico data-only signature comparison
Research commit `fe25df723fc6bd262b4146372d21b88ae4c30b57`.
Run https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52141486110 job 161231305135 PASS.
R06 vendor archive re-fetched using original bounded script; exact archive SHA256 `c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455`, exact GBOS SHA256 `a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae`, 32768 bytes, header checksum valid. Header CGB flag 0x80, cartridge type/ROM size/RAM size bytes 00/00/00; these are embedded ROM metadata, NOT actual cartridge hardware capabilities. R06-visible phrases System Information, CPLD Version, BIOS Version, OS Version located; literal KY Technology and assembly date not present (absence of literal text does not prove different cart). Vendor file identity not verified against the user's installed OS.

Existing X-series source reference: untoxa/VGM_player exact `d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff`; header `f61b23a7b3b569237e3ef3588d74bbd32ceb32f4`, spi.c `5c6afd97e889bb8e78e28c69488590604b2074fc`, diskio.c `9bebdc173c953fc6964418a775b402cb0c93ed52`, pffconf.h `569138896fe87d929eb4f8d35f8ec1be201f69f6`. Reconfirmed PF_USE_WRITE=0, hardware busy wait unbounded in xmit_spi, original disk_readp ignores block CRC and can set cache after failing token; existing R02 bounded/verified read model remains mandatory. Do not copy driver as-is or assume X7 and Kaico mappings coincide.

A raw byte-pattern scan (NOT aligned/reachable disassembly) for SM83 absolute load/store and HL/BC/DE immediate address shapes within A000–BFFF found:
- Zero matching shapes for all three existing X-series reference registers BD00, BD01, BD0A.
- 123 total shapes; five addresses with both absolute read and write shapes: A000 (2/1), BE00 (6/7), BE80 (2/4), BF00 (7/21), BF80 (1/25).
This prioritizes investigation of a different potential address family, not a register map: arbitrary ROM data and unaligned bytes can produce false positives; computed addresses may produce false negatives. No commands, unlock values, operation sequences, or code executed from this OS. No physical mapper write is authorized, even for read setup. Need control-flow-aware static analysis and vendor/owner OS revision confirmation before protocol semantics. User's existing backup of exact OS file (if already available) may be compared offline. Do not request live save files, game collection or overwrite original SD. Reported KY clone history is secondary evidence, not identity proof (https://blog.marg.host/2020/08/02/game-color-edgb-flash-cart/). Kaico product page https://www.kaicolabs.com/blogs/news/gb-gbc-flashmaster describes cartridge selection using microSD, not programmer API or register map.

## 3. Native BlueRetro: actual stock FPGA serialization witness
Research commit `c22e85b0329a88dfe616c36b3c4bbbdc4ff557ec`.
Run https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52141781242 job 161232187756 PASS.
Icarus Verilog 12.0 actual official serializer `uart_packet_wrapper_tx.sv` blob `40677fef1372b75ba68034b07539af037b975e1e` from official FPGA `a01aa375147943cbcd4a41f41585220d55e0c28a`. Source-gated stock system_monitor.sv blob `3a4dd41a200936095a87cae98665438868d4e175`: channel 2 takes high and low bytes of live buttons separately. Testbench reproduces this exact mux shape with a UART-always-ready stub and real stock wrapper closed-menu wake path; **not** full system monitor, physical clocking, arbiter, UART receiver or board. Real MCU CRC code compiled unmodified from MCU 63ed3b...: C blob `370c565e3211c5d3632d2e4ab2140399cbb8d0f4`, header `2cad40b42a9363d34f436b9f09d852813707e4a3`. Both Git blob hashes checked.
- Case 0 stable gameplay 0200: actual transmitted raw 0200, official CRC accepts.
- Case 1 synthetic change after high byte transmitted: physical model changes 0200 (closed menu, no buttons) -> 0008 (open menu, A). Actual serializer sends 0208, a mixed word never present in either input state, CRC accepted by actual MCU decoder. R04/R06 gameplay raw gate accepts this mixed word. This is a reproducible isolated RTL witness, **not an observed hardware bug**.
- Case 2 testbench-only latch of initial 0200: changed live inputs but transmitted 0200; CRC accepts. Demonstrates candidate atomic snapshot concept ONLY, no actual FPGA code modified. Snapshot preserves coherent old state rather than proving appropriate freshness or release. Full arbitration/snapshot acceptance timing, mode transition, event versus solicited data, and request identity remain unresolved. Do not simply poll stock channel 2 or rely on CRC; no Bluetooth advertisement, pair, or live input test.

## 4. Next bounded qualification (R08)
- Flash issue relieved, not RAM issue. Model exact LVGL pool/workload and task stack requirements before changing allocator. Validate frame decode CPU time, target drawing, UVC, native menu/gameplay, recovery, thermal/power in future explicitly approved physical stages. Keep official firmware rollback protected. Do not repartition.
- Qualify actual FPGA monitor/arbiter/wrapper with atomic snapshot acquisition at accepted transmit, hold until completion, preserve stock menu event semantics; separate correlated request/reply route, stop/drain on failure; test timing and CRC with original stock MCU parser and separate proposed telemetry. No FPGA programming or production change.
- Continue unmodified BlueRetro role with measured RAM feasibility, authorized peer and receiver fail-neutral. Existing ESP/R04/R05/R06 code is reused; no full runtime HID yet.
- Review Kaico signature candidates using controlled disassembly (no OS execution or republishing), confirm exact owner backup hash/board and documented mapper, separately keep X7 route. Only transport-qualified R02/R06 verified sector/FAT model after all gates. First physical diagnostic remains enumeration-only. No live card or port open.
- Preserve all future wireless transfer, Google Drive, photo/camera, IR, wireless print, EverBoy and native gameplay features from baseline.

## Reproduction and custody
Use three hosted workflows in branch and exact input revisions above, plus evidence/CHR-R07_CI_EXCERPTS.txt. No deployment artifact. R07 matrix path glob also triggered an identical rerun when static scan file was committed; primary recorded measurements are the two original jobs. Native host decoder test:
```sh
cc -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined -g research/chr_r07_rle/{rle,test_rle}.c -o /tmp/chr-r07-test
ASAN_OPTIONS=detect_leaks=0 /tmp/chr-r07-test
```
