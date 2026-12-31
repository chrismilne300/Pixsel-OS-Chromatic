# CHR-R81 — offline status, JTAG clock and power review

**HARDWARE HOLD remains.** No device commands, compiler, new firmware file,
or new owner test package. R80A is preserved and the stock one-shot lock
unchanged. The R76/R09 candidate remains unapproved; CHR-USB03–08 locked.

## 1. Status-register evidence

R80A's vendor scan and read-only device-code process completed successfully
with exact expected target and stock identity. Actual 0x70026020 sets bits
5,13,14,17,28,29,30. Required mask 0x60006000 passes; the previous
0x8E380BBF blocked mask matches only 0x20. The public vendor TN711E Table 6
and UG714-1.0.6E Table 5-1 leave memory_erase bit 5 without polarity/timing
description. Bit 31 (bulk erase in progress) is distinct and clear. The
exact previously pinned openFPGALoader v1.2.0 implementation expressly
uses bit 5 high as a completed SRAM erase, and polls for high, not low.
This supports a normal/latched completion interpretation in a running stock
design; it does **not** prove semantics on the exact hardware. The independent
actual stock code read showed all requested completion/security/init/wakeup
bits set. SER comparison-done bit18 is clear; error bits clear are not an
independent full SRAM CRC/readback test. No actual programming occurred.

An independent offline status reviewer reproduces the bit-mask decision,
preserves the bit5 hold, and never gives programming authorization. 35/35
synthetic tests pass, including every original blocked/required bit and
invalid register inputs.

## 2. Newly identified configuration-clock discrepancy

Official UG714-1.0.6E section 3.4.1 and Table 3-7 note revision A devices
require at least 15 MHz JTAG configuration clock (100 MHz max). The same
restriction appears in UG714-1.0.4E. The pinned stock and R76 projects and
actual tool reports target device version A. The actual scan lists possible
A/B and related variants, so the physical die revision is not independently
identified by the shared ID; the CLI reports the requested GW5A-25A target.
Do not assume device version B, or confuse requested target with identification.

R80/R80A requested 2.5 MHz but the GWU2X reported 1.33 MHz during scan/read;
SUG502E describes 1.33 MHz as the cable default. Read checks succeeding at
this rate establish detection/read transport, not necessarily a valid SRAM
data clock. SUG502E Figure 4-16 shows GW5A-25A read device codes at 2.5 MHz;
that is a read example, not SRAM programming. SUG502J external-flash example
at 2.5 MHz is also not SRAM write evidence. A lower-clock direct configuration
example on a different device is not equivalent. Vendor Programmer might
switch clock internally during programming; no verified evidence found.
The pinned official ModRetro README (a01aa375147943cbcd4a41f41585220d55e0c28a,
blob 4af901176403a15cb2c00a2620909a6077f36614) supports GWU2X over USB and
shows a 6 MHz openFPGALoader *detection* example. It does not qualify direct
SRAM configuration clock, nor endorse bypassing the Gowin guidance.
Third-party Chromatic SRAM instructions corroborate the intended volatile
workflow but lack exact effective clock/raw status evidence for this unit.
No new frequency selection or hardware experimentation proposed; do not
blindly change the clock, cable driver, programmer or status mask.

## 3. Actual compile-report power comparison

Re-audited exact R04B stock and R09 actual owner power reports. Stock SHA256
matches R65 receipt; R09 SHA256 matches owner R78 archive. Both report
identical part, version, tool, ambient input 25 C, typical process, commercial
grade, no board thermal model, no VCD/SAIF, no heatsink/airflow, 0.125 default
toggle rates. All eleven reported clock domain frequencies match.
Rail totals and voltage/current/power arithmetic agree within rounding.

| Estimate | Stock R04B | R76/R09 | Delta |
|---|---:|---:|---:|
| FPGA total (mW) | 182.665 | 157.574 | -25.091 (-13.74%) |
| Dynamic (mW) | 123.033 | 97.936 | -25.097 |
| Estimated junction (C) | 29.910 | 29.236 | -0.674 |

VCC accounts for -23.690 mW and -19.742 mA. VCCX and VCCIO33 estimates
decrease, VCCLDO unchanged, VCCIO18 increases 0.002 mW (0.001 mA).
PHY_CLKOUT dynamic estimate falls 15.354 mW. All five rails use identical
reported voltage settings. usbintsclk estimate rises 0.001 mW.
These are comparable **model estimates**, not actual battery current,
physical rail margins, board strap voltage, short-circuit/inrush/wakeup,
temperature with the shell closed, or analog validation. No physical
electrical qualification follows from them. Prior exact 125/125 pin-report
match, source/constraint/CRC/timing audits retained. Opaque PHY reset and
native QSPI CDC/ownership assumptions remain unqualified.

## 4. Decision / approach

Do not release another R80 retry or custom candidate until the clock/status
questions have credible exact-device evidence. Ask vendor or manufacturer
to clarify (draft in support-questions.md; NOT sent) or qualify on dedicated
development fixture rather than a valuable consumer unit. After independent
clarification and separate explicit owner approval, only one stock-only
volatile SRAM rehearsal with status/UserCode and normal disconnected boot.
No persistent flash operations. Stock rehearsal is not recovery from a
custom configuration; no automatic custom authorization. Preserve all
evidence, no repeated baseline reads just for progress.

References:
- https://cdn.gowinsemi.com.cn/TN711E.pdf (Table 6).
- https://cdn.gowinsemi.com.cn/UG714E.pdf (UG714-1.0.6E sections 3.4.1, 3.4.2 Table 3-7 and Table 5-1).
- https://www.manualzz.com/doc/87891466/gowin-arora-v-25k-fpga-configuration-guide (earlier UG714-1.0.4E).
- https://cdn.gowinsemi.com.cn/SUG502E.pdf (section 3.1, Figure 4-16).
- https://cdn.gowinsemi.com.cn/SUG502J.pdf (external flash example, not a recommended operation).
- https://github.com/trabucayre/openFPGALoader/blob/v1.2.0/src/gowin.cpp (pinned, previously verified object, SHA256 bc4918dba231310d7ba18e4a75c4e4d64a7ac622b4d919370dc6e6d8ab477421).
- https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/README.md
- https://github.com/bricklife/modretro-chromatic-fpga-examples
- https://www.reddit.com/r/ModRetroChromatic/comments/1t5r6as/ (third-party, no exact clock evidence).

Reproduce offline from private original inputs (Python with lxml):
```
python audit_power.py /private/stock/evt1_x2.power.html /private/R09/evt1_x2.power.html --output power-audit.json
python status_review.py /path/to/chr-r80a/owner-review/owner-review.json --output status-audit.json
```
