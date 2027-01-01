# Phase 2 external AI research review (2027-01-01)

Status: research only. R96 A is running on owner's PC, result pending. Do not
interrupt it, apply further changes, or program hardware. Estimates and claims
in the external research are hypotheses unless measured or pinned-source verified.

## Verified against source / R95 owner evidence

Pinned Shiny Relay f38b41dc689741e7a51eb4917077999e754c0600. Retrieved directly:
- fpga/esp32t/src/rtl/BSP/system_monitor.sv (21103a4c54dd4b6967c59cab451dbcccc70207ea)
- fpga/esp32t/src/rtl/BSP/uart_packet_wrapper_tx.sv (2a5d6118dc480524e1d24d9f636f538da89cd4bd)
- fpga/esp32t/src/rtl/BSP/cart_xs.v (784070c23e645e7fd9861866c8f365ac2cd44a00)

R95 synthesis XML (evt1_x2_syn_rsc.xml) reports 19,616 LUT, 2,114 ALU, 11,731 registers,
55 BSRAM. These synthesis metrics must not be conflated with PnR aggregate logic
21,967, CLS 11,312, etc. The system monitor has 230 direct / 859 inclusive LUT;
children account for 60 arbiter, 517 TX wrapper, 52 RX wrapper. Hierarchical
attribution is not a measured net saving from any edit (including logic potentially
absorbed by hierarchy). The TX packet wrapper already implements an 8-bit serial
CRC and rate limiter; do not infer that all its LUTs are redundant. Inspect mapped
logic before any proposed refactor.

System monitor is not a generic polled SPI telemetry table: actual output is a
parallel UART channel/byte-position case (lines 633–691), with live network and
cart byte overrides on channels 11 and 12. Version is actually defined around
536–540 and emitted on channel 6. Temperature, power control, palette, game key,
link events, boot mode and live status must remain exact. A shadow RAM would
change update/read semantics and could lose events; do not implement it as an
equivalent edit without proof. Possible low-risk investigation: exact combinational
decoder regrouping (all 4096 channel/position selectors, default zero, dynamic
payloads, unknown/reset behavior) and mapped A/B measurements.

The proposed shared global tick is not equivalent: cart_xs contains distinct gclk,
hclk and QSPI domains; its timeout, starving and measured-duration counters
are used for timing/protocol. No reset removal, tick-coarsening, counter truncation,
CDC changes, pin changes, floorplan guesses, or telemetry delays accepted.
X-randomized two-state simulation alone does not prove reset safety.

Cart_xs has no CRC table to move out of BSRAM; its existing CRC is arithmetic.
Its ring and FREAD's 512x16 dual-clock window use real capacity and simultaneous
access contracts; cannot simply pack two independently dual-ported memories into
one dual-port block. No BSRAM reductions measured. R95 submitted XML shows counts
but not a complete per-instance geometry/port-use table. R95 ZIP has no .srr or .twr
file (routing failed); use actual report names rather than suggested grep examples.
Do not move save/stream buffers to PSRAM or remove duplicate-looking storage
before proving latency, ownership, throughput and read/write collision behavior.
No blanket LUTRAM conversion while slices are nearly full.

The original stock composite USB remains intact (previous R96 exact comparison).
The FlashGBX approach is different in ownership and emulation lockout. Do not
claim it is smaller or fits on this device without comparable compilation figures;
nor claim uniqueness of PIXSEL OS or a universal guaranteed routing threshold.

## Next gate after R96 A returns
1. Compare actual hierarchy XML of R95 and R96; syn_compare.py handles exact XML
   or evidence ZIP without extracting the archive, distinguishes direct/inclusive
   attribution, and emits per-path deltas (missing paths not silently zeroed).
   Six local checks passed including R95 owner fixture.
2. Use synthesis-only runs on fresh verified source copies (Gowin documented
   run syn, SUG1220 https://cdn.gowinsemi.com.cn/SUG1220.pdf; verify owner tool
   logs). Reuse pinned build.tcl source/options and substitute only terminal
   run all -> run syn in a separately hashed experiment script. Baseline and
   CRC candidate must use identical tool, settings, pins and independent clean
   workspaces. Compare XML module counts; timing/CLS/routing still need PnR.
   No measured runtime/savings yet. Do not add unverified compiler flags.
3. CRC sharing is research-only pending full HDL simulation and equivalence. The
   external SBY mode equiv example is invalid: reference lists bmc/prove/live/
   cover/prep, not equiv (https://symbiyosys.readthedocs.io/en/latest/reference.html).
   Build explicit gold/candidate miter with realistic shared clocks, reset and
   memory semantics, meaningful output assertions; distinguish bounded checks
   from proven induction. Run pinned benches on both before promoting. Do not
   assume ten seconds or a passing finite-depth check proves all reachable states.
4. Only promote measured feature-preserving improvements; require zero unrouted
   nets, full timing/pin/CDC and separately verified recovery before hardware
   qualification. Preserve wireless, ordinary gameplay, cartridge/save behavior.
