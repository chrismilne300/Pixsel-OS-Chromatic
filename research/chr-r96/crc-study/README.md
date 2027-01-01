# CHR-R96 isolated CRC sharing study

Status: **research-only source candidate and arithmetic/structural checks**.
Do not include this candidate in R96 A/B configuration-only experiments.
No Gowin compile, HDL simulation, device access or programming was performed.

## Why

R95 synthesis reported `u_cart_xs` at 2,268 LUT, 193 ALU, 3 BSRAM. The pinned
source independently calculates CRC32 for two byte sources and for the ring
buffer. The first two are mutually exclusive states of one operation sequencer:

| State | Original CRC byte | New selection |
|---|---|---|
| S_FRDATA (14) | sp_in | sp_in |
| S_RCYC (10) | x_bus_q | x_bus_q |
| S_CRD (6) | x_bus_q | x_bus_q |

The generator introduces one combinational byte selector and one CRC result for
those three assignments to the operation CRC register. It does not edit
enables, state transitions, opcodes, reset/abort paths, buffer depths, CRC
polynomial, FID's shift path, or the independent ring CRC (which can execute
concurrently). Input selection is exactly equal in every case label where the
result is used, for any selected byte/CRC value. An unknown state cannot match
these ordinary exact numeric case labels.

This may reduce duplicate combinational networks and downstream result
multiplexing, but the extra input mux may increase timing delay, and synthesis
may have optimised the original already. No LUT, BSRAM, routing or performance
savings are claimed. This is independent of the A/B compiler option study.

## Reproducible offline check

Upstream repository twodayslate/shinyrelay, commit
`f38b41dc689741e7a51eb4917077999e754c0600`.
Use the exact original bytes of `fpga/esp32t/src/rtl/BSP/cart_xs.v`.
The expected Git blob and SHA256 are pinned in `crc_share.py`; altered
input, including CRLF-normalised input, is deliberately refused.
The generator writes only a new output file and refuses replacement of the
original or any existing file. It does not run a compiler or touch hardware.

```text
python verify_crc_share.py PATH_TO_PINNED_CART_XS_V
python crc_share.py PATH_TO_PINNED_CART_XS_V NEW_RESEARCH_ONLY_OUTPUT_V
```

The test performed against the fetched pinned blob on 2027-01-01:

- PASS: exact source pin, three intended RHS changes, inverse reconstruction
  byte-for-byte, and expected state branches.
- PASS: symbolic source identity for the three use states, enumerating all
  32 five-bit state values.
- PASS: 1,065 CRC arithmetic pairs (basis vectors and arbitrary values)
  against the independent Python zlib reference.
- PASS: 10,000 deterministic arithmetic update iterations with concurrent
  independent-ring updates.
- PASS: altered source refusal.
- Candidate SHA256
  `90a9acf7963fa8f6ae023a3d99084e7e076cf34cd00acffa15c69e3e665a011e`.

The arithmetic model is not a Verilog simulator and the sequence check does not
establish sequential whole-module equivalence. Before integrating, run pinned
upstream cart_xs benches unchanged for both variants, including read/checksum,
reset/abort, FID, flash-copy and concurrent ring verifier behavior, then compare
isolated synthesis and P&R with all other inputs/settings fixed. Inspect timing
and CDC; do not infer equivalence solely from successful compilation.
