# CHR-R87 — independent review adjudication and ChromatiX evidence

2027-01-01. Owner supplied external AI assessment. Checked primary documents and pinned public objects; **no device access, flash readback, config load, driver changes, new firmware or hardware clearance**. Previous R86 evidence preserved, CHR-USB03–08 remain held.

## Verified and corrected assertions

- **JTAG clock**: UG714-1.0.6E §3.4.1 (printed p16) explicitly constrains JTAG configuration; §3.4.2 Table 3-7 (p18) gives JTAG TCK timing and note 1 requires at least 15 MHz for A-version devices. The note expressly exempts other versions from this minimum. This is not master SPI CCLK, and the table is not the JEDEC ID table. The outside review's claim of unconditional compliance at 1.33 MHz is contradicted by the cited primary source. No implication of current device damage from the previous successful detection/read. R84 discrepancy remains unresolved.
- **IDCODE**: the external review now acknowledges no public separate mapping for minor steppings. Existing observed family/target match is good evidence, not a proof of die stepping or a successful custom configuration. R81/R86 qualification scope unchanged.
- **Status**: TN711-1.0E Table 6 names memory_erase but does not provide a description for bit 5. R81 already established that the pinned loader expects a high bit for erase completion. The owner's stock is observed normal, with named initial error bits clear. Do not describe bit 5 alone as an active failure, and do not infer full CRC/readback proof. The cited public issue #557 is an unresolved Tang Primer 25K programming problem, whose reporter states physical DONE was not asserted despite reported success. It supplies the same raw status in a problematic workflow, not a clean verification of configuration. The 0x0001F020 example identified by SUG502 is for GW1N-1, not a GW5A-25 healthy reference.
- **USB**: ChromatiX repo pinned main 81ce56529a7ccd0cad45789e1e4d62238b063f0f README blob d54a372da9a6caa7d7dba0b25fc647bb72cf793d expressly reports USB enumeration only after flash boot for its implementation. EDA 1.9.12.04 required, which matches the R65 compiler evidence. Official ModRetro FPGA README pins 1.9.12.03 for its own production design (different implementation). Treat lack of candidate USB enumeration as a plausible limitation, not universal behavior proved across all FPGA implementations or proof of failed programming. R76 expected USB identity cannot be the sole evidence of a future temporary configuration. Its distinct FPGA source identity (0.8 debug vs stock 18.14) was verified in R86, separate from the UserCode.
- **Backup scope**: ChromatiX scripts/chromatix_flash.py blob 709dde18df94e3a0fc7fa2e3b116c2eaf8dfc16f specifically defines a 1 MiB bitstream area, and its backup validates size, rejects all-FF and reports a hash of one read. It is not a full 4 MiB factory flash acquisition, two-read comparison, independent restore attestation or proof of installed flash equivalence. Do not infer chip population/capacity on this particular console.
- **Backup side effects**: exact pinned openFPGALoader v1.2.0 Gowin dumpFlash path invokes prepare_flash_access; the GW5A branch resets the FPGA and explicitly clears SRAM before enabling flash access. A read of the external flash is therefore not the same as a nondisruptive read-only device-code scan; it alters current configuration state. Recovery assumptions matter even before any proposed backup. No backup execution authorized.
- **Switch off**: official pinned top.v blob fa60189ec47c85caad67815f07bdb326cfab59cf describes USB-powered switch-off as a logic condition and gates native USB reset on POWER_ON_FPGA. The cited README's switch-on requirement does not establish FPGA rail collapse when USB is present. R75B unchanged; not recovery from different temporary image.
- **Persistent recovery**: ChromatiX author documents working restoration on community hardware and warns about risk. This is valuable precedent, not exact owner-device proof. A wrapper backup or a distinct version string is not sufficient to guarantee recovery. No persistent programming, no backup, no workaround recommended or performed.

## Useful architectural research opportunity

ChromatiX describes open replacements for USB PHY, PSRAM controller, video pipeline, system monitor and a virtual-cartridge route resident in PSRAM. Its reported BIOS mode and simulation are useful offline study targets for original Pixsel OS development. They do not establish cartridge SD access or wireless transfer, nor qualify the owner’s hardware. Compare licensing (per-file BSD/GPL) and interfaces before any reuse. No new code or bitstream integrated. Preserve native stock-MCU approach and cartridge-side SD priority.

## Source references

- https://cdn.gowinsemi.com.cn/UG714E.pdf#page=24 ; #page=26 (configuration interface, exact device family)
- https://cdn.gowinsemi.com.cn/TN711E.pdf#page=7 (status table)
- https://cdn.gowinsemi.com.cn/SUG502E.pdf#page=39 (example is GW1N-1)
- https://github.com/trabucayre/openFPGALoader/issues/557 (open problem report, scope different hardware)
- https://github.com/enjoy-digital/chromatix/tree/81ce56529a7ccd0cad45789e1e4d62238b063f0f
- https://github.com/trabucayre/openFPGALoader/tree/befbab4f646207dbaf1daf8b144dd980ad283dd5
- https://github.com/ModRetro/oss-chromatic-console-fpga/tree/a01aa375147943cbcd4a41f41585220d55e0c28a
- R65, R75B, R76, R78, R79, R81, R84, R85, R86 retained project evidence.

Next: independently study the open-source architecture offline, not repeat baseline scans. Manufacturer clarification remains necessary for the disputed configuration requirement and owner-specific recovery. No device operation required of the owner.
