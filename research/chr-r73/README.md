# CHR-R73 — Board-family, configuration and recovery evidence

**Offline audit complete; hardware remains HOLD.** R07 unchanged; no
recompile, no programmer calls, no cartridge/SD commands. USB03–08
still locked. Owner reports a later 2025–2026 Chromatic with an official
ModRetro rechargeable pack. Exact PCB revision, strap, power/temperature
conditions and configuration path have not been measured. No disassembly
requested.

## Board and charging

Verified six new pinned stock/fork source blobs. Twelve source inputs
including charger I2C polling, codec initialization, ADC and native
PSRAM/QSPI paths have stock/fork-identical Git blob IDs and no diagnostic
replacements. R07 system_monitor.sv equals pinned stock byte-for-byte
after reversing only the version declaration/package change. The whole
aud_system_top_8_16 top-level instance is identical to stock, as are
the CHG_EN_FPGA, appear_off and FPGA_LED_EN assignments. This establishes
source preservation, not identical physical charger start-up/reset or
an independent hardware safety qualification.

Stock source explicitly distinguishes newer boards (VERSION_DET low,
temperature sensor) from legacy weak pull-up boards. Owner's model makes
the low strap expected, not demonstrated. In the R07 design, cartridge
power and control shifter enable remain static zero, both board straps
retained. Later-board low pad behaviour matches the native OFF condition
for the original address/data/reset/control paths, while audio/address
pin directions differ in fork. Pre-configuration and physical voltage/
leakage remain unknown. With a rechargeable pack, do not introduce a
research configuration before confirming power and recovery conditions.

## Exact compiled configuration

R07 log confirms JTAG GPIO reuse disabled, CRC enabled, security enabled,
no hotboot/multiboot/MSPI jump, stock USERCODE 1337D00D (not a unique
diagnostic signature). This is the same pinned process-config blob as
stock, except the narrowly scoped reporting-option adjustment from R64B.
No JTAG pin multiplexing change requested.

Gowin UG714 (25K Arora V), sections 3.4 and 4.4, specifies SRAM
configuration volatility and security blocking post-configuration
readback. The source-level tool documentation and owner log together
establish the R07 security setting; actual generated FS header has
not yet been inspected. Status/DONE and CRC indicators are distinct
from a full independent readback. Don't infer physical JTAG availability
from the build option.

## External flash recovery: source proof and warning

The pinned openFPGALoader v1.2.0 GW5A-25 model targets external flash.
The new exact spiFlash.cpp source and previously recovered gowin.cpp/main.cpp
show the nominal dump path calls prepare_flash_access, including reset,
volatile SRAM erase, SPI mode entry, SPI flash reset/power-up and read,
then exits SPI mode and issues reload. In the inspected path the actual
flash payload transfer is reads; no persistent write/erase routine is
called, but it is **not literally a read-only device operation**. It
changes configuration and flash operating state; the caller discards
the boolean dump result. Its restoration and timeout behaviour have
not been tested on this unit. Do not run dump or reload at this stage.
Stock firmware updater is not an independent test of this path, and
this diagnostic's USB descriptors and normal data routes differ from
stock (see R71/R72).

For a genuine flash comparison, the release .fs ASCII file must not be
compared directly against raw flash bytes. The pinned loader's FsParser
uses MSB-first packed bytes for external flash and bit-reversed bytes
for its SRAM transport. The new inspect_fs.py checks exact R72 and
release file hashes, configuration header fields, and reports packed
stream fingerprints; compares R07 .bin against both orientations.
It never saves a bitstream or launches a device operation; it reads
three supplied local files and prints a JSON receipt. It does not check
Gowin-specific frame CRC computation, validate installed flash, or
assert the compiled bitstream fully matches RTL. 17 synthetic fixture
cases passed, including exact hash mismatch rejection for each input.
Actual files pending; do not treat synthetic receipt as physical evidence.

## Next action

Collect these three exact local files, without connecting the device:

- Official stock v18.14 recovery asset, 7,465,794 bytes.
- R07 evt1_x2.fs, 7,197,666 bytes.
- R07 evt1_x2.bin, 895,376 bytes.

Retain actual files privately; publish only derived audit metadata.
No further compile asked for until actual header inspection and a
specific independent recovery decision. A security-off test would
require a deliberately scoped new build of our own diagnostic and
qualification of the device/tool readback capability; do not modify
the protected stock image or attempt to circumvent its security.
Remaining: physical power/strap/recovery, opaque reset coherence, native
QSPI address capture. The previous timing pass remains scoped to reported
paths. Actual hardware testing requires separate authorization.

## Sources and reproduction

- Official ModRetro changelog (v18.11, 18.12, 18.14): https://github.com/ModRetro/oss-chromatic-console-fpga/blob/main/CHANGELOG.md
- Official ModRetro FPGA repository explains USB-connected programmer access: https://github.com/ModRetro/oss-chromatic-console-fpga
- Gowin UG714E, sections 3.4 and 4.4: https://cdn.gowinsemi.com.cn/UG714E.pdf
- Exact loader tag source, commit befbab4f646207dbaf1daf8b144dd980ad283dd5: https://github.com/trabucayre/openFPGALoader/tree/befbab4f646207dbaf1daf8b144dd980ad283dd5
- Stock/fork source commits from pinned R04 manifest, exact blob fingerprints in board-recovery-audit.json.

    python test_inspect_fs.py
    python inspect_fs.py /path/to/stock.fs /path/to/evt1_x2.fs /path/to/evt1_x2.bin
    python audit_board_recovery.py /path/to/Build-Manifest-R04.json /path/to/r73_sources ../chr-r71/diagnostics /path/to/R07/gowin.stdout.log /path/to/r70_sources /path/to/pinned/evt1_x2_process_config.json

No raw owner reports, bitstreams or downloaded source files committed.
