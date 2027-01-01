# CHR-R88 — community architectures and stock board-compatibility comparison

2027-01-01. Reviewed the third external-AI assessment. No device access, flash backup/read, firmware update, new image or programming action. CHR-USB03–08 remain held. Previous R87 findings preserved.

## 1. Corrected interpretation of flash access

The external review now accepts the UG714 version-A JTAG-TCK conflict and acknowledges the SRAM-clearing backup side effect. Neither acknowledgement establishes the actual effective clock or exact device revision. Do not treat "mandatory CRC verification" as established: R79 previously found the pinned GW5A SRAM loader skips its checksum comparison and does not establish independent complete readback. Its flash write/readback behavior is separate from SRAM configuration. The pinned GW5A dumpFlash route resets/clears SRAM and enters GW5A-specific configuration SPI access; inspection of the called prepare_flash_access and gw5a_enable_spi functions shows no synthesized generic JTAG-to-SPI user bitstream loaded in that path. Thus the requested generic SPI bridge pinout audit is not grounded in this implementation. This corrects the outside review's mechanism without implying the resulting physical pin state is safe. The post-access routine attempts reset; it is not proof of successful restoration. A 1 MiB backup cannot establish unused upper flash regions or installed-image equivalence; the preserved verified release file is not a full owner-device backup. No recovery promise follows.

Gowin UG714-1.0.6E §4.1 and §4.2.4 describe high impedance before wake-up and programmed functions after GOE. A high-impedance FPGA output is not equivalent to an inactive external power rail or enable; external pulls, voltage and peripheral polarity determine board behavior. The stock CST has locations but no explicit per-signal IO_PORT pull settings for CART_PWR_EN or CART_CTRL_OE. Physical external resistor population and behavior cannot be inferred from CST. Do not ask owner to open board or test rails. An installed updater that recognizes stock firmware would establish normal detection, not restoration after different or interrupted configuration. The R86 version tag is independently different from stock, not guaranteed updater recovery.

## 2. Source-level board-interface delta

Pinned sources and exact Git blob receipts in board-architecture-audit.json. Stock ModRetro a01aa375147943cbcd4a41f41585220d55e0c28a (18.14); ChroMagic e611a1ef36eb9aa93f706d836f5b0e46129d7137 (1.0.1); ChromatiX 81ce56529a7ccd0cad45789e1e4d62238b063f0f (main). Parsed active IO_LOC lines only; ignored comments; counted named location rows, not every package ball or P&R I/O.

Stock 125 rows, ChroMagic 129 rows, 117 common and all 117 assigned same locations. Eight stock names absent; twelve ChroMagic-only names. The eight unrepresented stock sites are CART_PWR_EN, LINK_CLK_DIR_LV, LINK_SD_DIR_LV, VERSION_DET, CART_CTRL_OE, VERSION_DET2, DISPLAY_ID, CHG_EN_FPGA. All eight stock package sites are also absent as literal location tokens from ChromatiX's pinned platform file. The source check does not prove physical board state or what a community release actually does. The community code may target a distinct board generation. Verify exact board revision, native stock control behavior and electrical evidence before any migration. ChroMagic's SD-related ESP32_IO0 constraint differs from stock; its 1.0.1 SD repair cannot be copied automatically. Keep R76/18.14 board and charger controls, not wholesale community HDL, as reference.

## 3. Reuse decision

ChroMagic official README describes a custom MCU AND FPGA design using a native SD card attached to the ESP32. Its actual SD module uses the ESP32 SD host, not cartridge microSD. Owner relies on Kaico cartridge-side microSD; native slot population is unconfirmed and no soldering desired. The ChroMagic virtual-cart manager caps ROM at 4 MiB and save at 128 KiB and has save publication/recovery logic; useful architecture references. Its physical maintenance mux is source-level ownership selection, not proof of fail-safe later-board power/level-shifter startup, and does not demonstrate Kaico/EverDrive SD access. It is not sufficient by itself.

ChromatiX pinned main contains an open PSRAM subsystem (arbiter, BIST, QSPI and framebuffer line readers), open USB integration and virtual cartridge with source-reported 3.5 MiB ROM and 128 KiB RAM. Its virtual cartridge cache has 16-byte cache lines, with RAM write-through. Debug mode replaces stock ESP32 UART passthrough on the USB CDC port; BIOS and debug bridge mutually exclusive. The game-library study explicitly proposes ChroMagic-compatible protocol as future work in this pinned revision, not a confirmed drop-in implemented feature. The two PSRAM maps and control APIs differ. No external debug/whole-memory host interface should be assumed necessary or enabled by default. Avoid opaque USB IP replacement until board-specific compatibility is understood. No actual source integration, simulation, benchmark, electrical review or candidate generation performed during R88.

Priority: preserve stock 18.14 board bring-up and MCU; use ideas from these projects for an original Pixsel menu, offline interchangeable cartridge backends and modeled save/ROM lifecycle. Continue cartridge-side SD through independently qualified Kaico/EverDrive functionality. Native SD playback and host-fed virtual cartridges are separate feature paths; don't require soldering or new firmware to develop the abstractions offline. Compare GPL/BSD file licensing before reuse. No change to stock image.

## References

- https://github.com/cursedtoast2/ChroMagic/tree/e611a1ef36eb9aa93f706d836f5b0e46129d7137
- https://github.com/enjoy-digital/chromatix/tree/81ce56529a7ccd0cad45789e1e4d62238b063f0f
- https://github.com/ModRetro/oss-chromatic-console-fpga/tree/a01aa375147943cbcd4a41f41585220d55e0c28a
- https://github.com/trabucayre/openFPGALoader/blob/befbab4f646207dbaf1daf8b144dd980ad283dd5/src/gowin.cpp
- https://cdn.gowinsemi.com.cn/UG714E.pdf#page=58 and #page=62
- R79–R87 private project evidence.
