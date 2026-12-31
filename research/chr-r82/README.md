# CHR-R82 — offline native memory and display boundary closure

**Hardware hold retained; no device access or new candidate.** R80A remains a
read-only stock evidence record; no volatile stock write was attempted. R81's
unresolved configuration-clock, status semantics and target-specific recovery
conditions remain unchanged. This work is verification of the existing actual
R76/R09 owner compilation, not a repeat synthesis or a programming authorization.

## Actual compiled digital connectivity

Input: R78 owner `evt1_x2.vg`, SHA-256
`ade90bbf0c295ab5a33ff964bf3130282d3a459df8ca6183c39bbdebcb9979c4`;
matches R78 report-audit receipt. Reproduce:
`python audit_boundary.py /path/to/evt1_x2.vg > boundary-audit.json`.
Run twice: byte-for-byte identical report. Standard library only.

Parsed 82 module definitions, 355 top-level instances, 665 top signal bits,
125 pad bits, 88 output/bidirectional pad bits and 6,970 conservative
edges. No top assignments, undeclared cells, unmatched connection expressions
or unrecognised ports. Hierarchical instances are intentionally opaque:
every input, including clock/reset/enable, and every bidirectional pin may
influence every output/inout. Sequential feedback and pad input/output
paths are included. This is an overapproximation of digital connectivity, so
absence of reachability at this boundary is useful even without a model of
the internal QSPI engine. GSR is driven from VCC. Supplies are not signal
outputs of nonconstant cells.

The six QSPI pads are all input-only; after their IBUFs they connect only
to the instantiated memory system. That instance exports exactly 20 bits
(PSRAM chip enable, clock, DQS data/enable and eight DQ data/enable pairs).
There are no remaining externally-connected framebuffer/menu/BIST status
outputs of the compiled memory instance. The native source contains such
signals; synthesis prunes their external routes in this specific candidate.

| Graph seed / conservative fault model | Reachable pad bits | Other output/inout bits |
|---|---:|---:|
| All six QSPI inputs | 11 PSRAM | 0 |
| Each QSPI input individually (six separate tests) | 11 PSRAM each | 0 |
| All nine bidirectional PSRAM pad inputs | 11 PSRAM | 0 |
| All 20 memory block outputs forced suspect | 11 PSRAM | 0 |
| Combined QSPI/PSRAM boundary | 11 PSRAM | 0 |

Combined graph reaches 52 signal bits / 18 top-level instances: six QSPI
IBUFs, the memory instance and eleven PSRAM pad buffers. It reaches no
other FPGA output/inout (77 remaining). Independent negative controls inject
six artificial edges (charger enable, cart power, MCU enable, backlight PWM,
I2C clock and USB pull-up) one at a time; graph detects all six. Actual UART
receive source is also a positive control and reaches UART TX.

Thus, **for the observable digital netlist of this exact identity candidate**,
no path exists from native QSPI/PSRAM inputs or memory block outputs to
charging control, cartridge pads, panel interface, MCU enable/boot straps,
link controls, USB or native I2C. This closes the specific direct digital
propagation question, not QSPI internal CDC or PSRAM bus safety.

Actual pad driver checks reconfirm CART_PWR_EN/CART_CTRL_OE=GND,
CHG_EN_FPGA=VCC, ESP32_IO0/ESP32_MCU_D4=VCC. Stock top also drives
CHG_EN_FPGA=1. These are FPGA logic levels, not proof of physical rail or
charger condition. POWER_DOWN_IO has retained TBUF with fixed inputs.
No claim about external switching polarity beyond the stock source semantics.

## Important distinction: display and external feedback

Actual LCD_PWM output is OBUF(GND), and all six LCD_DB outputs use the
same LCD_DB_d[5] signal from the display block; there is no path from QSPI
to those pads. The retained LCD initialization/control block still has
its own outputs, so this identity-only diagnostic must NOT be treated as
a working Pixsel UI, a functional stock screen, or visually useful proof of
recovery. The original source's backlight policy drives zero while appearing
off or not initialized. There is no tested LCD illumination or image outcome.
USB identity and stock disconnected reboot evidence remain the relevant
future checks, not a diagnostic menu appearing.

External MCU UART is a separate path that cannot be dismissed: graph
conservatively reaches 27 output/inout bits including I2C SCL/SDA, UART TX
and display (but not cart power, charger-enable, MCU boot enable or USB).
The retained source system_monitor parses UART system_control, and the
aud_system_top passes system_control[0] software_mute into the shared
codec/PMIC polling controller. This is consistent with possible normal
mute traffic on the shared I2C bus; the coarse graph is NOT proof that
UART can arbitrarily change charger registers. The full codec/PMIC
transaction-state separation and error handling need a narrower source
and netlist review. External MCU mediation (QSPI activity and separate
UART traffic), analog supply coupling, physical strap/rail thresholds,
contention and recovery availability are outside the proof.

## Remaining gates

- No resolution of the R81 actual JTAG config-clock/revision and raw-status
  semantics; no authorization to change the clock or bypass blocked checks.
- No demonstrated recovery from differing volatile SRAM; previous stock
  no-file reload and read-only results are not a write/recovery rehearsal.
- Native QSPI CDC and PSRAM controller ownership/contention remain open
  inside the now-confirmed boundary. Shared I2C codec/PMIC control and
  PHY reset semantics remain distinct work items.
- The stock and candidate compiler/timing/pin/power-model and parser evidence
  remains intact, but no hardware/electrical qualification follows.

No new test package, firmware binary, programming instruction, device
connection or change to master; preserve CHR-USB03–08 lockout.
