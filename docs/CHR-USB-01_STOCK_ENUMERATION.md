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
