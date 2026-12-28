# CHR-R38 — stock USB release qualification and Cart Clinic audit

28 Dec 2026. Scope: exact released source metadata and isolated synthetic protocol replay. No physical device handles, USB line-state changes, firmware writes, cartridge/SD writes, or power changes. Reuses CHR-R18 stock USB audit.

## Release pins now matched to owner version labels

| Component | Release tag | Commit | Published artifact metadata (not downloaded) |
|---|---|---|---|
| MCU | [v4.6](https://github.com/ModRetro/oss-chromatic-console-mcu/releases/tag/v4.6) | 63ed3b62b16768ad2415c9e3b865b438ca40fcc6 | merged-flash_117777e.bin, 846608 bytes, SHA256 d65884c9f73c1d26d9ffeffe12808e7495b1058e6cb643fab76e4fcc5bf80d77 |
| FPGA | [v18.14](https://github.com/ModRetro/oss-chromatic-console-fpga/releases/tag/v18.14) | a01aa375147943cbcd4a41f41585220d55e0c28a | V18_14_14d4d7ba30da12477dd8f0af739b6e5ef7653805.fs, 7465794 bytes, SHA256 3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde |

GitHub releases and commits-by-tag fetched directly. MCU [sdkconfig.defaults 4–7](https://github.com/ModRetro/oss-chromatic-console-mcu/blob/63ed3b62b16768ad2415c9e3b865b438ca40fcc6/sdkconfig.defaults#L4-L7), blob 7a4e1bd481283925e53a2eaec567bc68a0e947e2, explicitly sets MCU 0.13.8, Chromatic 4.6. All three version labels match owner's screenshot, NOT cryptographic readback of installed firmware, NOT physical recovery verification. Artifact hashes retained as recovery provenance only. The R18 no-stock-cart-bus-route audit is therefore of the matching public release labels.

## Stock USB route remains closed

- [MCU main.c 236–259](https://github.com/ModRetro/oss-chromatic-console-mcu/blob/63ed3b62b16768ad2415c9e3b865b438ca40fcc6/main/main.c#L236-L259) and [342–352](https://github.com/ModRetro/oss-chromatic-console-mcu/blob/63ed3b62b16768ad2415c9e3b865b438ca40fcc6/main/main.c#L342-L352), blob 01fe261264593787292a12a12e3188f90b9be2db: internal UART1 is FPGA management, console separate UART REPL; see R18's 71-file audit.
- [Firmware version 264–297](https://github.com/ModRetro/oss-chromatic-console-mcu/blob/63ed3b62b16768ad2415c9e3b865b438ca40fcc6/components/osd/status/fw.c#L264-L297), blob baf0664bf7b7e75da526cd2b8a8dc443b132f3a0: console version read reports cached metadata, not arbitrary cart read. Owner already provided version photo; no reason to open the port.
- [FPGA top.v 539–641](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/top.v#L539-L641), blob fa60189ec47c85caad67815f07bdb326cfab59cf: cartridge interface connected to emulated CPU. [644–704](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/top.v#L644-L704) and [728–739](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/top.v#L728-L739): CDC serial data connected to ESP32 console, and CDC control signals affect enable and boot pin. [USB control endpoint 748–762](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/USB/USBUVCUART/usbuvcuart_top.v#L748-L762), blob a7873cda612cf8adaf297bca17f6b96366e85f1b, sets line-control state. Opening serial is not inherently passive even without writing application commands.
- Stock UVC can support visual observation of the stock menu only, not cart-address readout or SD filesystem transport. R18's verified system monitor/FPGA TX control/display PSRAM paths are not generic cartridge bus routes.

## New finding: Cart Clinic CLI's advertised read-only operation is not passive

Third-party CLI [a637538ca326df6c8f9483b46426368e5ad62c02](https://github.com/kingbootoshi/chromatic-cli/tree/a637538ca326df6c8f9483b46426368e5ad62c02), [README](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/README.md) and [protocol](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/PROTOCOL.md) describe a separate FPGA image in SRAM and USB serial then reset to stock flash. [cli.py 47–70](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/src/chromatic_cli/cli.py#L47-L70) unconditionally loads this image even for loopback and finally resets. Failure during initial load occurs before finally is entered. No guarantee of physical recovery on every failure. Owner permission would be needed for temporary image; no such step proposed.

Actual [read/mapper call chain 91–153](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/src/chromatic_cli/cli.py#L91-L153); [verify 235–240 / help 257–258](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/src/chromatic_cli/cli.py#L235-L258). Advertised read-only ROM verify bank selection changes cart mapper. No Kaico qualification or flash-chip check in verify path. This CLI's known flash target differs from owner's ST M29W640FT. No direct SD route.

Exact CLI Git blob 807070dde20de227aa9e41201beb580ab67337b4. Offline harness verifies Git blob, extracts selected function definitions via AST, executes them against in-process fake; no PySerial, subprocess or original session code used.

| Test | Actual synthetic requests | Result |
|---|---:|---|
| verify 16 KiB fixture | 16384 read / 0 mapper writes | pass |
| verify 32 KiB fixture | 32768 read / 2 mapper writes | pass |
| verify 64 KiB fixture | 65536 read / 6 mapper writes | pass |
| backup-save | 32768 read / 6 mapper writes | pass |
| loopback | 1 synthetic request, no cart read/write | pass |
| ROM high address echo alias | 2 reads | accepted despite wrong high bit |
| FRAM high address echo alias | 32768 reads / 6 writes | accepted despite wrong high bit |
| ROM low address echo mismatch | 1 read | rejected |
| short reply | 1 read | rejected |

9/9 assertions passed. Address-echo weakness is a modeled input mutation, NOT an observed physical device fault. Protocol says echoed exact address; client checks masked addresses in read_bytes and read_fram, so echo cannot alone qualify precise bus reach. Future test harness needs strict reply validation after transport/physical mode independently qualified. No code for physical use.

## Reproduce

Download exact public upstream cli.py from the link above as plain bytes; do not download vendor binary or run original CLI session. Run:

    python mock_audit.py /path/to/exact/cli.py > mock_receipt.json

10/10 Git blob hashes of six official and four third-party source files independently matched (from fetched text with original line endings). No physical access, resets, or device firmware changes.

## Decision

Continue owner-specific Kaico read-only research via independently verified mode/entry/exit. Official release-label match establishes source provenance; Cart Clinic still requires alternative FPGA mode and can send mapper writes even for nominal read-only command. Stock CDC is not a safe passthrough or bus sniffer. Do not invoke Cart Clinic, serial, JTAG, mapper commands or any firmware changes as part of this checkpoint. Passive visual observation remains separate. No test requested.
