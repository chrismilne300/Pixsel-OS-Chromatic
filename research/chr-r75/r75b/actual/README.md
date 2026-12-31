# CHR-R75B — actual stock reload PASS

On 2026-12-31 the owner supplied the actual R08 receipt and one-shot
marker, checked locally against the exact pinned report schema and
expected state. Marker contains exact report filename. Independent
offline validation has no failed checks; 18 replay/mutation cases pass.
No private raw owner report or marker published. This is real owner-run
hardware evidence, not an offline simulation or cryptographic attestation.

- Normal stock 18.14 before the operation, immediately after active
  reload with cable/power unchanged, and after the subsequent disconnected
  ordinary switch cycle.
- Single pinned GW5A-25 ID preflight, zero exit, 94 ms host process
  elapsed; pinned no-file reload with matched ID, exit zero, 217 ms host
  process elapsed. These are process runtimes, not measured configuration
  or boot latency.
- 51 post-dispatch PnP samples; expected stock composite disappearance
  and reappearance observed, no anomalous sample, matching post inventory.
  Owner independently confirmed visible restart and normal operation.
- No supplied firmware file, requested flash erase/write, cart
  commands or SD-sector read. One-shot reservation is retained.

## Qualification boundary and next step

This closes the stock-only active reload/ordinary power-cycle rehearsal.
Do not repeat R03 or R08, or remove the marker. This materially reduces
uncertainty about restoring a normally working stock configuration on
this unit, but does not establish full flash-content equivalence,
recovery after a malfunctioning custom SRAM design, or electrical safety.
The independent readback limitation from R73/R74 remains. R07 is not
authorized to load. USB03–08 remain HOLD.

Next proposed milestone CHR-R76: reconcile the remaining candidate
electrical/board-revision constraints (inherited 17 stock pin
differences, native power and reset/strap), vendor controller reset
and native QSPI crossing, and choose a bounded configuration verification
strategy consistent with the security setting. No further routine stock
scans or recompilation until a specific design change requires it.
Evaluate whether identity-only candidate should be reduced or revised
before first temporary SRAM load; no flash programming. Seek a supported
development fixture/vendor documentation if consumer-unit electrical
qualification cannot be established without disassembly or measurements.
A custom test needs its own explicit approval after candidate and
recovery acceptance criteria are satisfied.

    python verify_receipt.py /path/to/CHR-R75B-....json /path/to/CHR-R75B-one-shot.lock

Repository holds derived evidence only. No additional device calls by
this checkpoint.
