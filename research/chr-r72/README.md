# CHR-R72 — R07 owner compilation and independent post-synthesis review

**Offline report review complete. Hardware remains HOLD; USB03–08 locked.**
Owner receipt R07-20261231-194018-92aed9c9, Gowin V1.9.12.04 (64-bit),
GW5A-EV25UG256CC1/I0 revision A. Exact 92 source pins and four prescribed
R71 changes, exit zero. No additional source or timing constraints changed
by this checkpoint. No programmer or device calls.

## Reports

- All 32,846 reported timing paths, 20,220 endpoints, 22 TNS rows zero.
  Setup +2.778 ns, hold +0.213 ns, recovery +0.105 ns, removal +0.266 ns,
  pulse +1.965 ns. This is a report scoped result; not all crossings timed.
- All 125 routed pin locations and 223 explicit constraint attributes match
  the pinned CST; all 20 reported fields across 125 pins match R06A. 17
  differences from stock remain inherited (direction, and CART_AUDIN
  attributes). Not board-level electrical proof.
- Routed logic 12,289/23,040 (54%, previously 63%), 6,064 registers,
  37/56 BSRAM (67%, previously 83%); reported estimated on-chip power
  157.566 mW versus 193.092 mW. No physical power measurement.
- 216 warnings versus 215. Five normalized additions: ESP32_EN declaration
  initialization warning (actual synthesized FF has explicit INIT=0),
  unused ESP32_MCU_D3 and swept stream/color modules (expected from isolation),
  a new gClk to internal USB PHY CLKDIV relationship warning (OPEN).
  Four removals: undriven serial[63] and three CDC warnings. Remaining
  warnings not globally waived; see report-audit.json for delta and counts.

## Visible synthesis

- 82 module definitions; digital pad audit covers 33 cartridge output/bidir
  ports. Power and translator/control OE are constant low. The inherited
  legacy strap latch/state cone, including early startup low before legacy
  high-Z, remains unchanged and electrically unqualified. 4,096 strap
  sequences / 24,576 edges in two-state simulation. ESP32 IO0 and D4 static
  high; D3 unused. Native monitor/startup preserved.
- All 65,536 opcode/argument combinations using actual visible endpoint
  LUTs/FFs; 270 expected reply combinations, including PIXSEL-R71-ID.
  16,777,216 independent raw RX-count/TX-free-count assignments; timeout
  boundaries and reset cases. FLUSH output optimized away, as no longer
  required for short replies. No SD access or cartridge protocol enabled.
- Separate gate audit: 65,536 opaque status and gate cases; 32,768 coherent
  cases meet the defined contract. 3,510,272 aggregate independent mux
  output cases across 23 outputs; 256 idle-rearm next-state cases. Actual
  visible FF model reports USB reset release on edge 34 and ESP32 EN on
  edge 32,771. External/analog timing and vendor IP are not modeled.
- Opaque reset aliases n19_5 and n316_8 originate from different encrypted
  vendor blocks. Source contract requires n19_5 = n316_8 AND NOT busreset.
  Not independently provable through this netlist. Hypothetically
  contradictory combinations can permit a parser pop or EP6 selection
  when the other side blocks; these are abstract inconsistent cut inputs,
  NOT observed or shown reachable in the actual design. Keep closed.

## Clock domain inventory

Conservative structural tracing of 4,975 visible flip-flops of 6,064
reported registers, with opaque cores, memories and special primitives
as cuts. No additional timing exceptions.

| Launch to latch | Potential receiving pins | Interpretation |
|---|---:|---|
| QSPI to xClk | 22 | Native PSRAM bundled address concern from R70 |
| xClk to QSPI | 0 visible | Opaque FIFO cut; not proof of safety |
| hClk to USB | 0 visible | Audio/video data boundary removed |
| USB to hClk | 0 visible | Video/return data boundary removed |
| gClk to USB 60 MHz | 10 | Async clear of 2 release FFs and 8 reset-counter FFs |
| USB to gClk | 0 visible | MCU serial/boot/reset return removed |

No visible USB60 return path to the other enumerated native clock domains.
The new gClk-to-internal-PHY CLKDIV relationship is opaque; physical
reset recovery, metastability, and routed-bitstream equivalence remain
unproven. This is not a full CDC certification.

## Recovery and next bounded checkpoint

Owner local official v18.14 recovery asset matches recorded release size
7,465,794 bytes and SHA-256. Does not prove installed flash equivalence,
independent readback or recovery works on this board. Only output hash and
size metadata retained, not firmware. R73 should qualify board variant,
power/level/strap conditions, independent recovery strategy, opaque reset
contract and inherited QSPI crossing before considering separate owner
authorization for any temporary SRAM-only identity test. No flash writes,
cartridge commands, SD reads or generic updater. No needless repeat of R07
compilation requested; recompile only if subsequent changes required.

## Reproduction (offline only)

Use exact owner private reports and netlist; do not add raw files here.

    python audit_reports.py /path/to/private/upload /path/to/pinned/evt1_x2.cst ../chr-r71/diagnostics
    python audit_synth.py '/path/to/evt1_x2(1).vg' '/path/to/evt1_x2_syn.rpt(1).html' '/path/to/gowin.stdout(5).log'
    python audit_cdc.py '/path/to/evt1_x2(1).vg' report-audit.json
    python audit_usb_gates.py '/path/to/evt1_x2(1).vg'

The report parser uses the earlier chr-r65 parse_html_tables.py. Owner data
and artifact fingerprints are recorded in report-audit.json. These scripts
are evidence tools, not installers or programmers.
