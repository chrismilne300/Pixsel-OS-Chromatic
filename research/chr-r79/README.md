# CHR-R79 — exact frame validation and programming-tool qualification

R76/R09 firmware remains unchanged and unapproved to load. R75B physical
stock-only reload result is retained; do not repeat R03/R08. All R78 pin,
reported STA, netlist and artifact checks retained.

## Real bitstream frame audit

Exact stock v18.14 and R76 files checked read-only with the R74 empirically
validated CRC-16/ARC record parser, parameterized for the new final UserCode.
Stock and R76 share all twelve header records and pre-BSRAM slot records.
Only the distinct USERCODE differs in final command records. 11,072/11,072
candidate main CRCs, 5,632/5,632 candidate BSRAM CRCs, all modeled terminators
and later slot CRCs pass; 34,944 main+BSRAM CRCs across both images. The first
auxiliary slot seed remains unrecovered; its content is identical to stock.
This is file integrity evidence, not physical readback or analog proof.

## Newly identified loader risk

Exact pinned openFPGALoader v1.2.0 source blobs (previous R70/R75B evidence):
main.cpp 2fed5fb58ba1a7ffade4d0e62d3a3dc0c4464329,
gowin.cpp 4c25190837300d599ba94ae27d250d6b6377bd45,
fsparser.cpp 19820763b897696da6094b5d12bb0a1904de5d1b,
gwu2x_jtag.cpp 764abad0f48c898583a580c98c4128db6ab73a76.

MEM_MODE uses FsParser with reversed byte orientation, then resets/reloads
the FPGA, clears SRAM, transfers the .fs, and performs additional
finalization using FsParser::checksum (generic algorithm explicitly
described in source as not verified for GW5A). No requested external flash
write path in that mode. Exact offline reproduction of computed 16-bit
word: 0xDAA7 stock vs vendor comment 0x7836, and 0x29AB R76 vs vendor
comment 0x435A. Distinct trailing code words are 0x1337D00D and 0x50585276.
This does not establish exactly how hardware handles the later word, but
cannot assume that it retains the embedded diagnostic USERCODE. GW5 checksum
comparison is skipped, writeSRAM tests DONE only, and programSRAM's
failure returns are void; main may therefore report exit zero after failure.
eraseSRAM has an unbounded GW5A loop until DONE clears with internal
100,000,000-poll limits. This is not a proven bounded recovery mechanism.
Upstream PR #700 lists a proposed GW5 SRAM finalization correction; exact
PR diff not obtained, not qualified, not installed. No inference that
all GW5A loads fail. No-loader-command R75B rehearsal is not proof of this
different path. Do not issue a custom SRAM load using this pinned utility.

## Chosen next route

Official ModRetro FPGA repository explicitly supports Gowin Programmer
via USB. Gowin SUG502E identifies CLI help and GWU2X support; the documented
GW5A-25A operations include SRAM Program, Read User Code and Read Status
Register in SUG502J. Actual owner installation and exact operation indices,
driver and cable compatibility remain unknown. R79 inventory helper only
enumerates existing known Gowin installation binaries, hashes/versions and
captures uniquely present CLI --help, while physically disconnected.
No new install, download, driver change or JTAG operation. One ZIP report.

Once exact installed capability is demonstrated, qualify a single
stock-only vendor SRAM transport rehearsal (not a repeat of detection or
no-file reload), using the immutable official v18.14 file, explicitly chosen
SRAM Program mode and no flash/OTP operation. Require exact status and
UserCode observed before and after with same unit, known power supply,
empty slot, normal stock boot, one unambiguous target, no other programmer,
no surprise driver change, visible restart, operation terminated and
normal disconnected stock power-cycle afterward. Require raw documented
status bits DONE, security, init, wakeup; no error/edit/flash-program/erase
indicators. If flags are ambiguous, hold; the vendor SER CRC monitor is
distinct from config CRC and not a full readback. Never run any fallback
write or ambiguous operation. Device remains disconnected until reviewed.
No instructions for programming in this step.

Public context: vendor device datasheet establishes volatile SRAM is
loaded from external flash at power-up; ModRetro documents USB external
power and official Power Core. Third-party Chromatic FPGA examples
describe SRAM-only loading and return to stock after power cycling, useful
precedent but not physical proof on this unit. Official Cart Clinic
requires cartridge operations, not a suitable empty-slot rehearsal.
No battery removal/disassembly/voltage probing or flash dump requested.
Do not claim electrical qualification: stock-matching pads and retained
native power wiring reduce risk but do not prove physical rail or strap
behavior; native QSPI and opaque PHY still unqualified. If a supported
vendor route and safe recovery cannot be established, use a dedicated
development fixture/vendor support rather than a consumer unit. R76
not authorized; all USB03–08 locked.

References:
- https://github.com/ModRetro/oss-chromatic-console-fpga
- https://cdn.gowinsemi.com.cn/UG714E.pdf (Table 5-1, CRC/status and configuration)
- https://cdn.gowinsemi.com.cn/SUG502E.pdf (CLI help and cable selection)
- https://cdn.gowinsemi.com.cn/SUG502J.pdf (GW5A operations table)
- https://github.com/trabucayre/openFPGALoader/pull/700 (listing only)
- https://support.modretro.com/en_us/welcome-to-chromatic-power-options-ryhxbg_Rx
- https://github.com/bricklife/modretro-chromatic-fpga-examples (third-party)
- https://support.modretro.com/en_us/chromatic-firmware-updater-ryhoYnzCx

Reproduce offline:
```
python audit_frames_r76.py /private/official-stock.fs /private/R09/evt1_x2.fs /private/R09/evt1_x2.bin
```
