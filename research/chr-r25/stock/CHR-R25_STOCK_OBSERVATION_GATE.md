# CHR-R25 — stock observation gate / USB interface isolation

## Scope and result

No USB handles, COM opens, JTAG, firmware operations, cartridge register operations, live SD access, game launches, photo/save writes, or physical actions were performed. This follows CHR-R18's stock USB audit rather than reimplementing the R21 known-sector gate. User's earlier physical Device Manager evidence established stock USB enumeration; it did not establish cartridge data readout.

**New verified source finding:** the pinned official FPGA UVC streaming-class interface and CDC serial-control interface have distinct interface-index predicates. Ordinary UVC streaming negotiation is not a cartridge/SD command path. UVC visual capture could corroborate what the stock screen displays; it cannot corroborate raw sectors, detect a staging bank, prove a read-only native catalogue, or establish recovery. USB streaming negotiation includes volatile control changes, so it is **not** a claim that no device state can change. No streaming test was actually performed; no device write is being requested. Do not open COM5, program GWU2X or use an updater.

### Exact source evidence

Upstream [ModRetro FPGA pin a01aa375147943cbcd4a41f41585220d55e0c28a](https://github.com/ModRetro/oss-chromatic-console-fpga/tree/a01aa375147943cbcd4a41f41585220d55e0c28a):

- `esp32t/src/rtl/USB/USBUVCUART/usb_video/uvc_defs.v`, Git blob `d94986bfa5066e2c1e911c054fa3065012f430d3`: UVC control interface 0, UVC streaming interface 1. The photographed camera MI_00 and COM MI_02 are consistent with this layout, not evidence of exact installed binary equivalence.
- `esp32t/src/rtl/USB/USBUVCUART/usbuvcuart_top.v`, blob `a7873cda612cf8adaf297bca17f6b96366e85f1b`, lines 7–9, 430–529, 550–597, 680–681 and 748–762. The shared header parser passes wIndex to both class handlers; CDC accepts interface 2 and gates SET_CONTROL_LINE_STATE on request type 0x21, request 0x22 and length=0. UVC accepts interface 1. UVC committed scale flows to video capture/packetizer; CDC state flows to DTR/RTS pins.
- `esp32t/src/rtl/USB/USBUVCUART/uvc_control.v`, blob `59fb7ceb8154962923ec9962089ce017d76c31c3`, lines 15–27, 61–90. Its class selector requires the UVC VS interface and supported PROBE/COMMIT values. GET returns stream descriptors; SET updates received/probe/commit frame selection with valid data stages. Output scale selects YUY2 stream size (46080/184320 bytes). This class controller has no cartridge bus signals.
- `esp32t/src/top.v`, blob `fa60189ec47c85caad67815f07bdb326cfab59cf`, lines 661–704: CDC DTR/RTS drive ESP32 boot/enable logic. A serial terminal can alter this state merely by opening/closing the port; "do not type anything" is insufficient isolation. Shared USB reset/lock effects and host behaviour are not covered by index-exclusivity reasoning.

Upstream [ModRetro MCU pin 63ed3b62b16768ad2415c9e3b865b438ca40fcc6](https://github.com/ModRetro/oss-chromatic-console-mcu/tree/63ed3b62b16768ad2415c9e3b865b438ca40fcc6):

- `components/osd/status/fw.c`, blob `baf0664bf7b7e75da526cd2b8a8dc443b132f3a0`, lines 262–283: fwversion prints cached version and app descriptor fields. It does not list cartridge contents. It is not sufficient to make serial port opening safe.
- CHR-R18 already audited all registrations and the separate internal UART: there is no demonstrated stock direct cart readout command.

### Actual new offline check

`check_uvc_isolation.py` takes a local checkout of the official FPGA pin as its only argument. This run verified four exact Git blob hashes, checked the relevant source expressions/control wiring, extracted interface numbers, exhaustively evaluated index predicate disjointness for 131072 (header_ready,wIndex) combinations, and evaluated one positive CDC and one negative UVC control-line-write predicate. See `uvc_isolation_receipt.txt`. This is a finite source predicate check, **not Verilog simulation**, timing/glitch verification, USB traffic capture, hardware approval, or installed firmware proof. Icarus and Verilator were not available in this worker. No third-party source is copied into this release.

### Owner observation now

If the Chromatic is already running and connected, and its stock menu or stock game catalogue is already visible, a phone photo is the strict zero-command option. Keep the stock firmware, Kaico and microSD unchanged. A photo of a menu already visible needs no game launch, restart, menu input, setting change, save or diagnostic. Do not assume a photo proves the overlay map or independent sector reads.

For a separately authorized ordinary capture session, ModRetro documents [using Chromatic as a webcam in OBS](https://modretro.com/blogs/blog/how-to-record-and-stream-gameplay-on-chromatic). Select the existing “Chromatic - Player 01” video source in OBS; no serial control, Cart Clinic, player-number changes or firmware updates are needed to view an already-running screen. Stop if the screen unexpectedly resets, the OS asks for a firmware/update workflow, or the requested camera is not present. Do not follow game-launch or setting-change steps from the broader guide for this restricted gate. UVC video control negotiation modifies volatile streaming state; this proposed observation is not a zero-traffic test, not physically executed here, and is not permission to proceed if all device-side writes remain prohibited.

[Official updater guidance](https://support.modretro.com/en_us/chromatic-firmware-updater-ryhoYnzCx) also excludes non-ModRetro cartridges from its save operation support. Cart Clinic, temporary FPGA load and serial/GWU2X access are not alternatives here.

### Evidence still needed for true read-only gate

- R20 recorded 35 overwritten live activation bytes under coherent mapping and a marker-clear flash-shaped recovery path; R21 recorded no archived stock read instruction retained in prefix. R24's compact payload does not establish a non-aliasing physical map. A menu photo cannot solve these.
- Obtain vendor written confirmation, matching installed cartridge/board identity and exact released archive, of the physical decode/aliasing (particularly 08–0F vs 18–1F staging), volatility/retention under power/reset, marker power-on state and an independent stock recovery entry that cannot execute a corrupt overlay; alternatively a qualified non-driving external trace covering those conditions. Existing GB Interceptor stock video is not such a trace.
- Then prove the R21 independent-sector diagnostic under that explicit mapping; never substitute menu-cache or visual directory names for sector reads.

**Disposition:** stock screen capture is a distinct visual-only capability; exact source pin index isolation is offline-qualified. No newly qualified safe native SD path, hardware ROM build, or approval to write the device.
