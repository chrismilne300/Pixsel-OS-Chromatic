# CHR-R70 — clock-domain inventory and recovery qualification

Status: **offline research complete; hardware test still HOLD**. The R67A/R06A
candidate, stock baseline and owner receipts are unchanged. USB03–08 remain
locked; no programmer, device operation, flash write or SD transfer was performed.

## Synthesized candidate

R69's digital isolation results and R68's positive reported STA slacks remain
valid within their stated scope. The exact owner netlist was independently
traversed across 102 module definitions and 6,602 visible flip-flops. The
identity parser (45 FF) and RX/TX FIFOs (52 FF each) are all on PHY_CLKOUT
(60 MHz). The six directional clock warnings were located:

| Launch → latch | Potential visible receiving pins | Boundary |
|---|---:|---|
| QSPI → xClk | 22 | bundled PSRAM address; FIFO data cut |
| xClk → QSPI | 0 | encrypted FIFO cut, not established safe |
| hClk → USB | 55 | audio samples and video bank/reset metadata |
| USB → hClk | 4 | video consumed/reset return |
| gClk → USB | 36 | descriptor player ID and reset clear |
| USB → gClk | 11 | ESP32 UART/boot/reset controls |

These are structural potential connections, not timed or sensitized paths.
Opaque cores, RAM and special primitives are cuts. No clock false-path exception
was added, and no physical metastability, voltage, reset or board strap claim
is made. The identity block's single clock does not prove the composite USB
system is isolated; retained DTR/RTS and serial data reach ESP32 hardware control.
Audio can cross as a multi-bit sample; video uses bundled bank metadata and a
publication/consumption protocol. QSPI address capture is not shown to be
bounded by an acknowledged hold. The hypothetical schedule demonstrates a
possible mismatch if a delayed arbiter captures a following address, not a
measured fault or a demonstrated reachable system trace.

## Recovery qualification

Exact openFPGALoader v1.2.0 tag source and owner executable fingerprint are
recorded, not a reproduced Windows binary. GW5A-25 SRAM mode does not select
flash, but starts with reload, allows early return on erase/write failure, and
skips its software checksum comparison. GW5A erase polling needs an external
timeout. Vendor status fields are evidence of configuration state, not
independent readback. The 29/29 synthetic offline receipt test cases fail
closed on missing status, unexpected target, mismatch, timeout and error
conditions; success is only CONFIG_STATUS_REPORTED_OK_ONLY and never authority
to program. The classifier consumes supplied receipt facts and is not a
programmer launcher or process attestation.

Official ModRetro v18.14 release asset metadata is recorded in
source-recovery-receipt.json; the binary itself was not downloaded or
independently hashed. Matching version is not proof of installed flash equality.
R67A still reports 18.14/debug=0; the MCU JSON version omits debug status.
Do not rely on the stock updater to identify this modified build.

## Reproduce locally (offline, disconnected)

From this directory, using the original private owner netlist and R67A patch
inputs (do not add them to the evidence commit):

    python audit_cdc.py /path/to/evt1_x2.vg ../chr-r68/identity-report-audit.json
    python audit_source_boundaries.py /path/to/r70_sources source-recovery-receipt.json /path/to/r67a/patch /path/to/pinned/system_monitor.sv
    python test_recovery_gate.py

The source directory is grouped into fork/, mcu/, loader/ and files use the
basenames in the verified Git blob receipt. All 17 fetched source blobs are
checked against their Git object IDs and two R67A patch inputs against SHA-256.

## Next bounded work (R71; proposed, not implemented)

1. Source-hardening candidate: keep native monitor/startup behavior, isolate
   USB-to-MCU DTR/RTS/UART paths and unneeded audio/video interfaces, use static
   identity descriptors, establish reset/permit coherence, keep all cartridge
   power/drive controls inert. Preserve or explicitly qualify normal MCU boot,
   board-revision strap behavior and QSPI/volatile PSRAM ownership. Distinguish
   diagnostic version from stock, without claiming official updater support.
2. Review exact constraints/electrical behavior and recovery path before any
   new candidate is approved. Obtain and separately hash official stock
   recovery asset; qualify recovery without relying on an exit code or
   treating GW5A hardware status as independent readback.
3. Recompile only changed candidate and repeat netlist/STA checks. No repeat
   of stock compilation just for R70. Only after these gates and separate
   owner authorization consider a bounded SRAM-only identity test; no
   cartridge, no SD access, no flash programming.

No firmware or device instructions are supplied by this checkpoint.
