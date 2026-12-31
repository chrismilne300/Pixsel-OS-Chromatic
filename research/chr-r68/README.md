# CHR-R68 — R67A identity-only routed report audit (2026-12-31)

Research-only. No programming, firmware deployment, or device access. R06A owner compilation receipt is at `research/chr-r67a/owner-build-receipt.json`. Audit the R04B stock, R05 reference and R06A candidate reports uploaded by the owner; do not publish the original logs or binary outputs. The JSON includes report SHA-256 provenance.

| Metric | R04B stock | R05 reference | R06A identity |
| --- | ---: | ---: | ---: |
| Logic | 71% | 74% | 63% |
| CLS | 88% | 90% | 85% |
| BSRAM | 79% | 88% | 83% |
| Estimated power (mW) | 182.665 | 204.520 | 193.092 |
| Warning lines | 211 | 213 | 215 |
| Unresolved clock relationship messages | 7 | 8 | 6 |

Gowin 1.9.12.04 x64 reports synthesis, placement/routing, bitstream generation and power analysis complete. Candidate STA covers 37,212 paths and 25,481 endpoints; zero setup/hold violations, all 22 TNS rows zero. Worst detailed setup/hold/recovery/removal/minimum pulse width slack respectively +1.024/+0.188/+0.299/+0.253/+1.960 ns. The reference's two negative recovery paths are no longer reported. This is a **reported STA pass**, not a claim that every domain crossing or external interface has been qualified.

All 125 locations and 223 explicitly checked pin attributes match the pinned constraints. Every compared pin report field is identical between R05 and R06A. Compared with stock, 17 ports change direction (16 address ports and CART_AUDIN); CART_AUDIN also differs in drive, hysteresis and pull strength. These pre-existing reference differences remain open for electrical review; matching pin constraints is not isolation proof. R67A removes only the two obsolete multicycle exceptions for optimized-away CART_DIN_r1_* endpoints, without relaxing retained constraints; exact SDC delta verified against original pinned bytes.

Reproduce using Python 3:
```
python research/chr-r68/audit_identity_reports.py <owner-report-directory> <pinned-original-cst-sdc-directory>
```
The report directory must retain the uploaded filenames, including duplicate suffixes. Original pinned CST and SDC are checked against expected Git blob IDs. The sibling CHR-R65 HTML parser is used. No generated firmware or raw owner logs are required or published.

## Next gate
Obtain R06A `source/esp32t/impl/gwsynthesis/evt1_x2.vg` (synthesized netlist, NOT .fs or .bin). Inspect actual primitive/net drivers for cartridge power enable, control OE and pad output enables, plus native cartridge core/USB data-path isolation. Review clock/reset domain crossings, external bus electrical assumptions and independent recovery qualification separately. Six unresolved clock relationship messages and unqualified hardware remain. No deployment or USB03–08 activity authorized. No SD card access demonstrated. Retain exact R67A source and constraints; no new build requested.
