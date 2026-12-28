# CHR-R18 — stock ModRetro USB route re-audit (28 December 2026)

Scope: source-only, no USB handles, device commands, firmware images, cartridge/SD/save access or writes. No claim of binary equivalence to owner installed v4.6 / MCU 0.13.8 / FPGA 18.14. Goal is first live Kaico catalogue, not generic programming.

## Reused baseline

- CHR-R01_RESEARCH_BASELINE, CHR-R03_USB_AND_BLUETOOTH_QUALIFICATION, CHR-USB-01_STOCK_ENUMERATION, CHR-R11_PICTURE_DISPLAY_AND_STOCK_USB_REUSE, CHR-R12_SHINYRELAY_X7_REUSE at CHR-R17 branch head ca4891b99f5dafc2899c030d57fd0168d9288993. These separate stock physical enumeration from custom FPGA and firmware mechanisms.
- Official MCU 63ed3b62b16768ad2415c9e3b865b438ca40fcc6, official FPGA a01aa375147943cbcd4a41f41585220d55e0c28a. Refetched recursive trees untruncated. 71 non-artwork C/H files in MCU retrieved and matched tree blob IDs; searched for command registration, UART, card/SD operations and generic cart access. Assets/fonts excluded; not exhaustive audit of arbitrary ESP-IDF third-party internals.

## Source evidence

| Blob and lines | Observation |
| --- | --- |
| MCU main/main.c 01fe261264593787292a12a12e3188f90b9be2db 236–259; 342–352 | Distinct internal UART1 FPGA management and console REPL. Main registers help; command registrations also found in components. |
| MCU components/button/button.c 0f62a1c097a2fb4bc461798b49a1c9b828bab3be 186–225 | poke registration implements button input, not storage. Do not send. |
| MCU components/osd/status/fw.c baf0664bf7b7e75da526cd2b8a8dc443b132f3a0 246–297 | fwversion prints cached version JSON. |
| MCU components/osd/system/serial_num.c 4eb9c0a08baa62767c3d1537e733ac11d603233e 87–154 | serialnum reports eFuse serial; don't request owner serial. |
| MCU main/fpga_tx.c 31fbc20a6e14b282a2a46d357e7dd039cc194873 53–69, 110–201 | Internal management messages are settings, palette, button, brightness and version; no cart readback. Internal UART is not USB CDC directly. |
| FPGA esp32t/src/top.v fa60189ec47c85caad67815f07bdb326cfab59cf 539–641, 644–704, 728–739, 796–870 | Physical cart signals exclusively routed from emulator to cartridge interface; stock USB serial is routed to ESP32 serial and encapsulates DTR/RTS boot/reset requests; system-monitor UART separate. No stock cart bus USB mux. |
| FPGA esp32t/src/rtl/BSP/system_monitor.sv 3a4dd41a200936095a87cae98665438868d4e175 157–191; 509–579 | Internal MCU→FPGA control/palette/button/version etc; return channels battery, buttons, audio/brightness, system control, PMIC, version, temperature, extended status and palette. No arbitrary readout command. |
| FPGA esp32t/src/rtl/BSP/mem_system_top.sv 5e07538f491c549638dd1438741bc88dc330cd16 38–82; 137–169; 171–217 | QSPI port assigned write-only into display PSRAM; framebuffer and OSD readout not cartridge SD or cart bus. |
| FPGA esp32t/src/rtl/EMU/emu_system_top.v b3fee7b3846925cdda9ce206aa99cbfdd52f45f2 155–186, 237–265 | SM83 cart requests a/rd/wr and data feed cart module. |
| FPGA esp32t/src/rtl/EMU/cartridge_interface.v 3c57ff59b16706f2a5bf4474582ebc7b3d554170 89–107 | Physical cart pin passthrough only (power, isolation, reset; active core). |
| FPGA esp32t/src/rtl/USB/USBUVCUART/usbuvcuart_top.v a7873cda612cf8adaf297bca17f6b96366e85f1b 158–220, 614–640, 680–681, 748–762 | UVC/UAC/CDC interfaces; CDC through UART; no card I/O endpoint established; line state control can affect MCU boot/reset (see CHR-USB-01). |

The four located console command registrations are help, poke, fwversion and serialnum. None supplies arbitrary cartridge memory or filesystem access. Generic UART/console open is not a passive test; DTR/RTS can affect ESP32 reset/boot. No generic CDC probe or JTAG command recommended. Official USB capture only sees the displayed frame; may support a **separate** live visual transcription of the stock menu if owner later requests PC-side observation, not native Pixsel file listing, no direct sector access, no ROM transfer. Avoid suggesting stock software can expose Kaico via USB mass storage.

## Known alternative workflows

CHR-R01 kingbootoshi/chromatic-cli pinned a637538ca326df6c8f9483b46426368e5ad62c02 documents Cart Clinic temporary FPGA route; distinct bitstream/session, requires actual approved load. Not stock running bitstream API, not qualified for Kaico SD. No recovery or device command authorization. CHR-R11 ChroMagic e611a1ef36eb9aa93f706d836f5b0e46129d7137 and ChroMagician 7e3dbe92aacd030a811f2343c350ef73949ded7d custom firmware paths differ, onboard SD not Kaico microSD. CHR-R12 ShinyRelay f38b41dc689741e7a51eb4917077999e754c0600 bridge uses custom FPGA network window and real SM83 WRAM program, documented X7 only; not stock and not compatible evidence for Kaico. FlashGBX known cart backup/program code uses separate FPGA and does not establish Kaico SD semantics.

**Decision:** no qualified supported stock-USB method in examined release for direct Kaico SD listing, memory access or arbitrary control. This is an exact published-source audit, not proof that undocumented interfaces cannot exist. R17P photo matching leading residue CRC is relevant to actual stock boot, not proof of SD decode. Continue with separately bounded evidence investigation; no firmware replacement, stock serial reset, guessed registers or test of live saves.
