# CHR-R97 owner synthesis evidence — 2027-01-01

All 54 allowlisted original files match the collector SHA-256 and byte-count inventory. No missing expected evidence. Evidence ZIP retained privately; no owner paths, logs or binaries published. All four case receipts show pinned Shiny Relay f38b41dc689741e7a51eb4917077999e754c0600, 91 FPGA inputs, 16 build inputs, 34 R94 source pins, Gowin executable SHA-256 585c12968550a960d1021287742672ff9d6bbeaee5623f6811dfc1f907a4af41, replication on, placement override 2. Synth-only, no device calls.

| Case | LUT | ALU | Registers | BSRAM | Disposition |
| --- | ---: | ---: | ---: | ---: | --- |
| baseline | 19616 | 2114 | 11731 | 55 | Report present |
| crc | 19604 | 2113 | 11733 | 55 | Research only |
| tmem | 20692 | 2115 | 13281 | 54 | Reject cost |
| line | 24355* | 2113* | — | — | RP0006 |

*Line values from failed compiler resource error, not hierarchy XML: 26577 logic = 24355 LUT + 2113 ALU + 109 ROM16, 0 SSRAM against device limit 23040. No hierarchy report, exit 1. Do not interpret synthesis-finish marker as success.

CRC u_cart_xs 2268 -> 2170 LUT (-98), total -12 LUT, -1 ALU, +2 registers, BSRAM unchanged. Mapping changes elsewhere; no full equivalence or timing claim. Retain research only.
tmem u_ramcart 583 -> 1527 LUT (+944), 450 -> 1998 registers (+1548), 4 -> 3 BSRAM. Whole design +1076 LUT, +1 ALU, +1550 registers, -1 BSRAM. Reject this mapping.
IF0005 unsupported distributed RAM warnings baseline 6, CRC 6, tmem 7, line 8. Inference attribute did not deliver cheap shadow RAM on this target/toolchain; hardware support in other configurations is not established by these results.

Next recommended bounded experiment: unchanged RTL with Shiny Relay documented placement 3, route 2, replication enabled, full place-and-route build-only as a control. Not yet executed. Preserve current feature set, existing stock recovery and all original files. Do not combine RAM conversions, disable replication or program hardware. Continue resource investigations only with measured changes. No firmware, timing closure, hardware feature qualification or recovery claim.
