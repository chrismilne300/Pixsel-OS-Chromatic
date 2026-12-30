# CHR-R62 — registration-free build route

2026-12-30. Owner declined Gowin EDA registration; no personal details or proprietary licence application required for the proposed open-source investigation. Do not use licence bypasses.

## Confirmed hardware baseline
CHR-USB-R02 owner screenshots: GW5A-25, IDCODE 0x0001281b, IR length 8; JTAG detection succeeded; owner confirmed normal stock boot. Zero SD sectors read. No FPGA firmware loaded and no cartridge commands executed in R02.

## Reuse candidates
- Official board design: https://github.com/ModRetro/chromatic_fpga — previous R60 target GW5A-EV25UG256CC1/I0 (device GW5A-25A).
- Project Apicula: https://github.com/YosysHQ/apicula (reviewed ref 2b32dffbbb0cb0d88b0b3f5e62e5e819d1f0889a). examples/gw5a/Makefile demonstrates GW5A-LV25MG121NES and packing GW5A-25A. chipdb_builder.py includes matching IDCODE 0x0001281b; gowin_pack.py has GW5A-25A support. This is family-level evidence, NOT evidence of exact UG256 package support or valid Chromatic timing.
- https://github.com/litex-hub/litex-boards/tree/a32bc4da10e4eaf23ca2434d95d466533dfa0131 — platforms/modretro_chromatic.py explicitly names exact device and devicename, provides official-derived board pinout including cart address/data/control, ESP32 and clocks; targets/modretro_chromatic.py includes cart GPIO and USB ACM options plus SRAM loader. BSD-2-Clause source. Defaults to proprietary Gowin toolchain. Generic cartridge GPIO is not approved for hardware use: it does not establish safe cartridge sequencing or Kaico protocol.
- Existing FlashGBX Chromatic implementation remains a reference, not a safe drop-in deployment: R52 shutdown write-strobe hazard and CDC issues must be resolved before use. Reuse existing audited SD logic; do not substitute cached file listings for actual reads.

## Next offline gate
1. Qualify exact GW5A-25A UG256 package mapping using nextpnr-himbaechel/Apicula. Confirm every needed pin, voltage, startup/shutdown and clock constraint against board source.
2. Build and statically inspect a minimal empty-slot diagnostic with no SD/flash writes; audit every output and tool invocation. No hardware load without explicit approval and rollback qualification.
3. Adapt existing cart bus protocol and Kaico SD read path only after real mode-entry and cleanup are qualified. Require repeatable 512-byte read compared against sector reference, then FAT32 directory enumeration.
4. Integrate validated stages into existing Windows diagnostics; wireless transfer remains later.

Local execution environment did not expose yosys, nextpnr-himbaechel, gowin_pack or importable apycula on the checked PATH. No synthesis, place-and-route, bitstream generation, hardware test or SD read performed in R62. Existing stock firmware untouched. No new user action requested.
