# CHR-R49 — official Chromatic bus/USB qualification and passive capture corrections

2026-12-29. Source-only. Official release labels match the owner's reported stock firmware (MCU 0.13.8 / FW 4.6 / FPGA 18.14); installed binary equivalence remains unproved. No device handle, UART open, JTAG, firmware image download, power change, flash, or actual cartridge/SD operation. No live test instructions.

## Reuse: no new stock transport invented

Reused R18 [stock USB re-audit](../../docs/CHR-R18_STOCK_USB_REAUDIT.md) (blob `0f4de3eb1fc73a437876bf780dac5e0d3c6a1555`) and R38 [release qualification](../chr-r38/usb/USB_AUDIT.md) (blob `189bab50d5f74f5999926a3bbddf1e87af8f23fb`). R18 audited 71 exact MCU C/H files, R38 checked matching official release tag commits and 9 CLI synthetic request tests. Neither demonstrated hardware. Existing R47 exact Kaico enable/read routine and R48 paired SPI capture verifier remain the components to reuse.

| Route | Evidence | Decision |
|---|---|---|
| Stock CDC COM | MCU REPL (help, poke, fwversion, serialnum per R18 71-file audit); FPGA physical cart bus routes exclusively through emulator. DTR/RTS may reset MCU, even when no payload is written. | No demonstrated arbitrary cart reads, CPU execution, wire CRC or card bus observation; do not open. |
| Stock UVC | FPGA video endpoint, existing official capture path. | Visual observation only, not actual sector bytes. |
| King's Cart Clinic | R38 pinned CLI uses temporary SRAM FPGA image and reset; nominal verify/backup-save may write mapper registers. | Different FPGA mode, physical actions not authorized and no Kaico qualification. |
| ChroMagic/Shiny Relay | R18 distinct custom firmware; internal SD or X7-specific FPGA/network routes. | Do not reuse as a claimed stock Kaico path. |

Official MCU [63ed3b62b16768ad2415c9e3b865b438ca40fcc6](https://github.com/ModRetro/oss-chromatic-console-mcu/tree/63ed3b62b16768ad2415c9e3b865b438ca40fcc6), official FPGA [a01aa375147943cbcd4a41f41585220d55e0c28a](https://github.com/ModRetro/oss-chromatic-console-fpga/tree/a01aa375147943cbcd4a41f41585220d55e0c28a). Current checkpoint fetched exact five further-relevant FPGA blobs and matched Git hashes (see receipt). No need to redo the prior source scan. Reinspection of official FPGA `top.v` 539–641 and 644–704, 728–739 confirms the same wiring: emulator core cart signals are the only inputs to physical cartridge interface; stock USB UART data crosses to/from MCU, not cart signals. The stock link port also connects to CPU serial hardware (`emu_system_top.v` 267–294, 401–406), not a generic host memory aperture; a stock Kaico sector service over that serial hardware has not been demonstrated.

## New evidence: important distinction in passive cartridge bus capture

Exact source revision as above. Core `esp32t/src/rtl/EMU/CORE/gb.v` blob `61144f4c58fa9d0fb19768df2c07521cad2612c6`, lines 178–189, 1148–1169. The core's active-low nCS is generated for external RAM **or internal WRAM** (CPU address C000–FDFF), not by cartridge I/O alone. ROM address selection goes through A15. Physical timing module `esp32t/src/rtl/EMU/cart.v` blob `9bfa448fa3349483c3221de879b302542c9b9638` lines 95–128 and 140–177 asserts CART_RD low at counter 0 even without an active cart read; it uses wr to change RD and only drives WR low during writes at counter 8 (normal) or 4 (double). Thus observing a low /RD or low /CS alone is insufficient to classify actual card traffic.

The exact R47 enable sequence includes 0213 (a logical "shadow" in stock capture). This **is an address in cartridge ROM space**, not internal Game Boy WRAM. In stock core normal CPU access, after boot ROM mapping removed and with DMA inactive, writes to it can drive physical /WR with /CS high. Therefore calling it a harmless RAM write would be unsafe.

| R47 key address | CPU-only address decoder target | nCS during valid phase | Capture relevance |
|---|---|---:|---|
| 0213 | Cartridge ROM region | 1 | Must retain write strobes with nCS high; cannot infer flash vs mapper or volatile latch. |
| BF00 and BF80 | Cartridge RAM aperture | 0 | Retain actual strobe, address, data and direction; Kaico decode still unknown. |
| BE00 | Cartridge RAM aperture | 0 | Read-response data, independent SD wire capture still needed. |
| C000–FDFF | Internal WRAM/echo | 0 | Do not call this a card write merely because nCS is low. |

The pure Python source model (`transport_source_model.py`) verifies the five source Git blob hashes, exhaustively checks 65,536 CPU addresses (boot ROM disabled, CPU access, no DMA), and records:
- 32,768 selected cartridge addresses with nCS=1 (ROM ranges)
- 8,192 selected cartridge addresses with nCS=0 (RAM ranges)
- 15,872 non-cartridge addresses with nCS=0 (WRAM/echo)
- 8,704 non-cartridge addresses with nCS=1 (all remaining)

Actual Python result in `transport_source_receipt.json`, all assertions passed. This is **a hand-transcribed logic model**, not Verilog simulation, electrical observation or proof of a Kaico mode. The physical timing module drives CS high initially before sampling nCS, can sample address at different phases, and pipeline/DMA/boot mapping (A15 forced high when boot-ROM selected) matters. It would be invalid to feed arbitrary pin samples directly into this pure address model without phase qualification. Full CART_A[15:0], CART_D[7:0], CART_RD, CART_WR, CART_CS, CART_CLK and CART_RST with common timebase to SD CS/SCLK/MOSI/MISO are required to decode and correlate a future passive acquisition; include safe direction/power evidence where available. Do not assume ROM select is /CS-low. R48 SPI decoder consumes only actual SD paired bytes, not physical cartridge byte values (different interfaces).

## New evidence: reset does not prove Kaico menu reentry

- `cartridge_interface.v` blob `3c57ff59b16706f2a5bf4474582ebc7b3d554170`, lines 3–7, 36–86, 89–107: independent cartridge power/isolation state machine, nominal hClk 16,777,216 Hz. POWER_UP ~50ms, SETTLE ~10ms, RUNNING, power-down ~10ms. It neither actively drives CART_RST high nor asserts it during normal RUNNING. Nonlegacy OFF drives CART_RST low, otherwise high impedance. Legacy output-enable follows the switch and pass signal differs from nonlegacy; exact owner board strap unverified.
- `top.v` 539–583: cartridge power-enable depends on hardware power state and FPGA clock lock; emulator receives POWER_GOOD=cartridge_ready. The emulator's reset state is not fed back as a command to cycle cartridge power. `emu_system_top.v` blob `b3fee7b3846925cdda9ce206aa99cbfdd52f45f2`, lines 190–229: core reset uses cartridge reset input, LCD state, power readiness and stock button-chord logic. The button-chord path sets gbreset, **not external CART_RST or cartridge power cycling**. A CPU reset by itself does not prove Kaico CPLD/NOR mapping returned to stock mode.
- `top.v` 213–246 describes cartridge-originated CART_RST monitoring; comments say 256 clocks, but implemented counter is four bits, compare 0xF. From asynchronously cleared state, after release the timeout goes true on xClk tick 16, then two synchronizer stages (ticks 17–18). Source-model calculation 18 ticks (~240ns at nominal 75MHz) before additional emulator hClk synchronization and clock gating; no actual pin timing measurement, and not a guarantee all physical reset pulses survive crossings. Do not assert the stale 256-cycle comment as a measurement.
- Therefore the cartridge's physical return-to-menu button and/or stock power cycle must not be assumed safe; those routes need actual documented stock behavior and isolated backed-up sacrificial media, as could trigger writes. No activation advised now.

## Qualification impact

There is no safe newly qualified direct stock USB sector transport. Actual Kaico mode entry remains unresolved. Passive acquisition of the genuine stock CMD18 reads is still the evidence path, but it requires authorized and electrically qualified hardware set-up, known stock recovery, and isolation from live saves/NOR/SD changes. Even stock boot may write. R48 offline parser requires full paired SPI bytes and matching independent same-card reference for LBA0 and LBA64; only capture accepted against those evidence requirements could settle physical read behavior. A stock-screen screenshot, USB enumeration, or joystick reset does not meet this gate. No deployable ROM or replacement firmware.

Reproduce pure source model with an already locally available exact FPGA source checkout: `python transport_source_model.py /path/to/exact/fpga-source`. No upstream source vendored; no physical device interaction. Source refs:
- https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/CORE/gb.v#L1143-L1169
- https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/cart.v#L95-L177
- https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/cartridge_interface.v#L89-L107
- https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/emu_system_top.v#L190-L229
- https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/top.v#L213-L246
