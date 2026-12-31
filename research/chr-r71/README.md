# CHR-R71 — isolated USB identity diagnostic source

**Source-only checkpoint. Hardware and USB03–08 remain HOLD.** R67A remains
untouched. No stock/reference rebuild, FPGA programming or SD operation.

## Actual changes (four source files, pinned R67A base)

- USB bridge physical control removed. ESP32 IO0 and RX (D4) are static high
  (normal boot/serial idle). EN uses the native 4096-edge shift delay on gClk,
  with explicit two-sample PLL-lock release and immediate PLL-loss reset. The
  32771-edge release is a source model; board startup not observed. Native
  system monitor UART2 (D11/D12) and console monitor logic remain.
- USB wrapper has no audio/video/native UART/player-number input. The only
  non-USB external clock input is CLK_24MHz; ERST is the existing console delay
  and power-switch reset. Opaque controller and PHY port wiring/names kept.
  Existing composite descriptors and local EP0 class replies are retained
  for bounded compatibility; advertised serial/audio/video data endpoints
  are intentionally nonfunctional. All data endpoint mux paths except vendor
  EP6 are corked, zeroed and denied. Static player zero preserves existing
  reset PID, with new bcdDevice 0x0271 and product string PIXSEL R71 ID (DEBUG).
  No new VID/PID assigned.
- Identity permit held during power/PLL reset, controller bus reset,
  offline, suspend or non-high-speed mode, and until two idle pClk samples.
  Shared reset clears parser, speculative FIFOs and TX bookkeeping.
  EP6-qualified commit signals; no old half-pair on rearm. PHY reset
  independently holds 32 cycles after two synchronized release samples.
  No class control output can reach MCU pins. Opaque controller output
  timing and high-speed enumeration remain unverified.
- Identity replies on EP6 advertise committed bytes immediately, avoiding
  previous short-packet/FLUSH accounting on speculative retry. FLUSH framing
  remains accepted but unnecessary for these small replies. No cartridge
  operations exposed. Device ID PIXSEL-R71-ID.
- FPGA monitor version explicitly 0.7 (dbg), not stock 18.14. Normal MCU
  protocol and monitor version encoding retained. Do not run a generic updater.

## Offline proof and next compile

Local source audit reconstructs four exact files, checks top USB port
whitelist, byte-identical native subsystem blocks, cartridge OFF ties,
and abstract 8192 permit/endpoint cases and boot delay. Not an HDL test.
GitHub workflow chr-r71-offline.yml reruns it and exercises extracted RTL
(65,536 parser pairs, both cartridge straps, PLL/bus/suspend/offline/idle
reset, non-EP6 endpoints, FIFO retries/flow). Encrypted PHY/controller not
simulated. Windows offline job validates four exact source replacements
and original two-line isolated SDC removal. CI is not Gowin PnR or
electrical proof.

Diagnostics is a compile-only R07 package for CHR-R72; it checks local
official stock recovery size/SHA-256 before invoking exact owner compiler.
No loading of stock asset or research outputs. Prior 92 pins, exact compiler
fingerprint, narrow reporting-option change, two removed obsolete
cartridge-data multicycle exceptions retained. No additional constraint
edits or timing waiver. Wait for offline job review before distributing
as a build package. No artifacts deployment-qualified.

## Explicit residuals

Native QSPI/volatile PSRAM unchanged to avoid changing required MCU menu/
console startup protocol; R70's bundled address/request hold concern
remains local to that path, not accessible from the isolated USB data
paths. Native board revision strap/physical voltage behavior and MCU
EN/IO0 timing require qualification. Vendor EP6 gated to high-speed;
original composite descriptor layout cannot prove enumeration. Post-build
netlist, timing, pins, recovery qualification remain required. Matching
official recovery hash does not prove flash equality or independent
configuration readback. No hardware authorization.
