# CHR-R85 — independent recovery precedent and actual configuration-pin audit

**Hardware hold remains.** The owner's later-model Chromatic and official
rechargeable battery pack remain unmodified. No new FPGA image, programmer
installation, device connection, hardware call, flash/OTP operation, or
new owner-run test was performed. Stock v18.14 remains the reference.
This checkpoint extends R84, not a firmware release.

## 1. Independent precedent, not independent qualification

The author of kingbootoshi/chromatic-cli reports testing an original script
on one physical Chromatic using openFPGALoader v1.1.1 on macOS: temporary
Cart Clinic FPGA configuration, serial communication and restoration via
reset. Their README says the packaged replacement CLI was tested using
simulation, not that all its operations were hardware-qualified. Raw logs,
silicon/board revision, effective TCK, rail measurements and independent
post-reset identity/status are absent. This supports the plausibility of
volatile reconfiguration and stock restoration on a Chromatic, not a
guarantee for the owner's Windows setup. No community executable or Cart
Clinic image was downloaded or run.

Pinned community commit a637538ca326df6c8f9483b46426368e5ad62c02;
README and cli.py Git blob IDs recorded in recovery-audit.json.
Pinned loader v1.1.1 commit 85be4fa02b2dd6a83716d7dfac3d25bbd260ff7b
compared to v1.2.0 befbab4f646207dbaf1daf8b144dd980ad283dd5.
GWU2X JTAG implementation is byte-identical; 14 key Gowin function bodies
are byte-identical, including SRAM programming, erase, status and reset.
Checksum summation loop matches; parser validation differs, so this is not
a whole-program equivalence claim. The earlier loader does not remove the
R84 transport issues.

Extracted the actual community wrapper's four relevant AST definitions
into an isolated namespace using fake process, path, serial and time
objects. Fourteen synthetic cases executed without a real device, file
image, external process or serial connection. Normal fake load leads to
reset. A failed load before the try/finally does not attempt reset;
serial/no-port/body failures after successful load do. Echo mismatch
prints FAIL without a failure exit; an unrelated first matching mock port
can echo PASS. Reset may fail after PASS or mask a body error. No subprocess
timeout or independently checked stock identity after reset. These are
demonstrated wrapper semantics, not observed owner-device failures.

## 2. Actual post-route package-pin and configuration evidence

R65 stock report and R78 actual R09 diagnostic owner report and synthesized
netlist matched their existing evidence receipts. The full package report
contains 191 listed I/O site rows (not every one of 256 package balls).
183 rows are entirely identical. Eight CART_D[0:7] rows differ only in
direction, io -> out. This refines R78's 125 matching top-level pin rows:
matching declarations/constraints do not alone prove matching synthesized
pad direction. The identity-only candidate has no cartridge receive path;
each affected pad is still a TBUF with GND input and CART_CLK_d OEN, not a
permanently driven output. This check is consistent with the R78 visible
cartridge isolation cones, not a startup/board-level safety certificate.

All 20 reported configuration-related alias rows match the stock report,
including 10 JTAG/mode/DONE/READY/RECONFIG_N aliases not assigned to user
logic. TCK/TDI/TMS input and TDO output match stock. Shared alternative
configuration functions also match. The 99 source process-config fields
match except USERCODE (1337D00D -> 50585276); JTAG-as-GPIO, MODE_IO, READY,
DONE and RECONFIG_N user options remain false, CRC/security enabled and
single multiboot retained. These are source settings/compiler output, not
physical strap measurements or parsed bitstream header claims. R78 header
audit is a separate observation.

## 3. Recovery boundary

Gowin UG987-1.3.3E §4.1 describes loss of SRAM configuration at actual
power-down; §4.2 describes MSPI configuration from external flash and §4.6
lists UG256C JTAG/MSPI support. These do not establish a physical reset or
power-cycle recovery on this particular installed board. Pinned stock top
contains POWER_ON_FPGA logic indicating USB-powered switch-off is a logic
state, with USB endpoint reset gating. ModRetro's power documentation
likewise states USB can supply the console independently. USB disconnect,
a blank screen or switch position alone is not an observation of internal
FPGA supply rails. R75B normal stock reload is valuable but cannot prove
recovery after a different temporary image or interrupted load.

Gowin DS1103-1.1E §4.2 figure 4-3 note 2 identifies the fifth character
of the device date code as the device version. The owner's model year
and detected JTAG ID are not an independent silicon-revision
identification. Ask the manufacturer to correlate it with production
records if possible, not the owner to open the console. No support request
was sent. Preserve the latest R84 supported-route questions: exact device
revision, supported volatile operation/clock on the onboard bridge,
status-bit semantics and recovery after completion or interruption.
A separately qualified fixture or manufacturer-supported procedure is
needed to cross this gate. No custom load, stock write, firmware update
or release approved; CHR-USB03–08 remain locked.

## Reproduction (offline; existing private evidence paths)

```
python audit_recovery_precedent.py <v1.1.1-source-dir> <R70-loader-dir> <community-source-dir> <pinned-stock-top.v>
python audit_configuration_pins.py <R65-stock-rpt.txt> <R78-candidate-rpt.txt> <stock-process-config.json> <R76-candidate-process-config.json> <R78-candidate.vg> <R65-stock-report-audit.json> <R78-report-audit.json> <stock-build_options.tcl>
```

Both audits were rerun and compared byte-for-byte to their JSON outputs.
No raw owner logs, firmware, third-party source copies or images committed.
The audits preserve hashes and relevant derived observations.

## Sources

- https://github.com/kingbootoshi/chromatic-cli/tree/a637538ca326df6c8f9483b46426368e5ad62c02
- https://github.com/trabucayre/openFPGALoader/tree/85be4fa02b2dd6a83716d7dfac3d25bbd260ff7b
- https://github.com/trabucayre/openFPGALoader/tree/befbab4f646207dbaf1daf8b144dd980ad283dd5
- https://github.com/ModRetro/oss-chromatic-console-fpga (pinned R73 top.v blob fa60189ec47c85caad67815f07bdb326cfab59cf)
- Gowin UG987-1.3.3E, §§4.1, 4.2, 4.6 (Arora V FPGA Configuration Guide)
- Gowin DS1103-1.1E, §4.2 figure 4-3 note 2 (GW5A series FPGA device datasheet)
- R65, R73, R75B, R78, R80A, R81, R84 project evidence and source references.
