# CHR-USB-01 — stock Windows USB enumeration
Date: 2026-12-27. Evidence: owner-provided Device Manager screenshots before/after stock USB connection and Hardware IDs views. No raw screenshots or unique device identifiers published. Owner approved enumeration only.

## Observed
| Windows entry | Hardware ID (non-unique portion) | Interpretation |
| --- | --- | --- |
| USB Serial Device (COM5) | USB\\VID_374E&PID_0101&REV_0200&MI_02 | Composite interface 02, stock serial candidate; Windows assigned COM5 on this PC. |
| GWU2X | USB\\VID_33AA&PID_0120 | Separate Gowin programming-interface enumeration. |
| Standard Serial over Bluetooth link (COM3 and COM4) | Not extracted | Existing Bluetooth serial ports, not selected for Chromatic USB test. |

Connected-view screenshots show the GWU2X, two USB Composite Device entries and Generic USB Hub; another view shows GWU2X and a composite/hub absent. The exact parent/child mapping and COM5 disconnect/reconnect repeatability are still to be confirmed. Hardware ID includes VID/PID and interface index, not a serial number. GWU2X revision was not reliably legible and is omitted.

## Source correlation
- ModRetro MCU README at 63ed3b62b16768ad2415c9e3b865b438ca40fcc6 (blob a785e58f710e48fa6153fbbea43695fc15d26bbf) documents composite USB and Windows COM endpoint for ESP32 flashing/debug, default UART baud 115200.
- ModRetro FPGA README at a01aa375147943cbcd4a41f41585220d55e0c28a (blob 4af901176403a15cb2c00a2620909a6077f36614) documents GWU2X support for firmware tooling.
- These support interpreting the observed names but do not demonstrate packet transport, FPGA access, stock firmware recovery or X7/Kaico filesystem access.

## Disposition
Observed stock enumeration of both endpoint types: PASS (limited to Windows device discovery). No serial session opened, no payload transmitted, no updater used, no FPGA or MCU flash, and no cartridge access performed or authorized. Confirm COM5 disappears and reappears on controlled USB disconnect/reconnect before closing gate A as repeatable. Record any unexpected device behaviour, no driver change. Separate approval required for any further device interaction; even a nominal receive-only serial session may toggle serial control lines or affect boot state, so audit stock interface behavior and driver settings first. No serial terminal launch, no JTAG detection/programming command at this gate.

## Owner confirmation and serial reset hazard (CHR-USB-01A)
Owner confirmed that COM5 disappears on disconnect following the request to disconnect/reconnect. The port's association with the Chromatic is confirmed; return was not explicitly reported, so full repeat-connect receipt remains open. Nothing has opened COM5.

Pinned FPGA source audit at a01aa375147943cbcd4a41f41585220d55e0c28a:
- `esp32t/src/rtl/USB/USBUVCUART/usbuvcuart_top.v` blob a7873cda612cf8adaf297bca17f6b96366e85f1b, lines 352–355: VID 374E, version 0200, product parameter 013F. It is not a fixed PID: `usb_video/usb_descriptor_video.v` blob 3f6f2a0193107c2b238cb8b8438f8ae1764218e5 lines 193–194, 751–754 update low product byte from playerNum; interface descriptors at lines 632, 676 identify CDC control 2, data 3. This explains the observed 0101/MI_02 pattern without treating it as a universal fixed PID or proof of exact installed HDL.
- `usbuvcuart_top.v` lines 680–681 and 748–762 map USB CDC SET_CONTROL_LINE_STATE to DTR/RTS. `esp32t/src/top.v` blob fa60189ec47c85caad67815f07bdb326cfab59cf lines 661–704 directly route those signals into ESP32 enable/reset and boot-selection logic. The signal effects are supported by source, irrespective of the ambiguous port comments on lines 738–739. Standard serial opening/closing or line-state changes can therefore reset the MCU or affect boot mode even if no UART bytes are sent. Do not assume a generic terminal or a serial library with transmit disabled is safe.
- Source version relationship remains version-label/source correlation only; not an installed binary equivalence claim. Windows driver open/close control transactions have not been measured, so software guarantees about no line-state changes cannot be made.

**Decision:** stop at USB enumeration. No generic serial monitoring on the user's console yet. Next offline work: validate host stack control request behavior with a simulated/test endpoint, separate a no-payload capture from any control-line operation, then seek approval for physical test only with known recovery and no cartridge. Optional passive Camera-class enumeration is still within original gate; no Camera app stream, serial, or JTAG open at this point.

## CHR-USB-01B — video class enumeration
Owner's additional Device Manager screenshot shows Cameras > Chromatic - Player 01, separate from the integrated webcam. Its displayed hardware ID is `USB\\VID_374E&PID_0101&REV_0200&MI_00` (also listed without REV). Same VID/PID/version as COM5, different interface index. Source correlation: pinned FPGA descriptor blob 3f6f2a0193107c2b238cb8b8438f8ae1764218e5 lines 233–246 and 311–315 define UVC video-control interface 0 and streaming interface 1. Thus stock Windows enumeration of the video class is observed. Streaming frame delivery, resolution, audio (source defines UAC descriptors but no live audio enumeration/test yet), and performance remain unverified. No video stream was opened as part of this diagnostic.

Gate A stock USB interface discovery result: PASS for observed serial, video and programming interfaces. COM5 disconnect confirmed by owner; complete serial reappearance receipt still not explicitly supplied. Raw screenshots withheld to protect personal identifiers. No additional driver, firmware, cartridge or storage operations authorized. Any later UVC capture or serial/JTAG session is separate from this observation.
