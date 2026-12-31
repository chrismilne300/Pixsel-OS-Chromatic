# CHR-R78 — actual R09 post-compilation review

Owner evidence ZIP SHA256 40cd56045557eb309c9d4b40feedded553af3a4f872796cb27474f911b006f4e, 12 exact files, integrity checked. Both generated firmware files match the original R77 receipt; no raw owner files or firmware published. All 125 reported stock pin rows match across all fields, 223 explicit CST attributes verified. 32,832 reported paths, 20,203 endpoints, 22 zero TNS rows; minimum setup +2.588ns, hold +0.130ns, recovery +0.074ns, removal +0.264ns, pulse +1.965ns. This is not comprehensive CDC or electrical certification.

216 warning lines, exactly one addition (unused CART_AUDIN input, deliberate) and one removal (ESP32_EN port-init warning). Four clock-relationship warnings remain. FS/BIN byte-equivalence established offline; header reports UserCode 50585276, security and CRC enabled, background programming disabled. This is not hardware configuration readback.

32 cartridge output/bidir pad cones checked plus input-only audio, 4096 strap sequences, 65536 actual synthesized parser pairs, 8192 common gate cases. Actual release flops have common asynchronous clear; parser/FIFOs and EP6 selection share the reset/permit cone. The parser cut with simultaneous reset and ungated valid is not a valid interface input; actual visible gate blocks valid during shared reset. The PHY status n19_5 still originates from an opaque PHY module, so equivalence to the two source reset terms cannot be independently proved. Native QSPI CDC, board electrical measurements and recovery from a custom SRAM state remain unresolved. Security stays enabled; no programmer, flash operations or device access. USB03–08 remain blocked. No new compilation requested at this checkpoint.

User preference (2026-12-31): collect future diagnostics/evidence into one matching-run ZIP where practical rather than requiring individual file uploads. Supply a short local collection command or helper that selects the intended run and copies only necessary files, never deletes originals, compiles, or accesses equipment. Keep firmware/data artifacts separate where needed for safe handling. Reuse this approach for other projects whenever feasible.

Reproduce with:
```
python audit_reports.py /private/R09-evidence /private/stock/evt1_x2.pin.html /private/R07/gowin.stdout.log /private/pinned/evt1_x2.cst
python audit_netlist.py /private/R09-evidence/evt1_x2.vg
```
