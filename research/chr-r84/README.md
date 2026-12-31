# CHR-R84 — resolved CLI frequency discrepancy and offline transport fault tests

**Hardware hold retained.** No device connection, stock or custom load,
new firmware, programmer build/installation, cable/driver changes or trial
on the owner's Chromatic. The actual stock read-only checkpoint R80A is
unchanged. All previous build, netlist, policy and stock reload evidence
retained; CHR-USB03–08 remain locked.

## 1. Vendor documentation explains observed frequency

New primary evidence: SUG502-2.3E, section 4.6, printed page 46, PDF page
56, states that the CLI frequency parameter is applicable to FTDI, and
U2X uses a fixed 1.33 MHz. The same statement appears in the later
SUG502-2.4E guide (English mirror, section 4.6) and SUG502J. This directly
explains the R80/R80A read-only logs. The requested 2.5 MHz is not an
effective GWU2X clock selection. The archived R79 actual CLI help
lists a 15 MHz option alongside its other nominal options, but does not
establish that it applies to GWU2X. The exact R80A reports both show 1.33
MHz and the selected GW5A-25A target, read ID/stock UserCode and raw status.
R80A has only two preflight stages, no reserved/attempted SRAM write.

This is **a route limitation, not a target hardware failure**. Given R81's
UG714 Table 3-7 revision-A minimum configuration clock of 15 MHz, this
CLI route is not demonstrated to meet the requirement. Do not re-run the
same cable/clock flags or assume the program automatically selects a
faster rate. Gowin's software and hardware docs still need exact-target
interpretation; scan/read success is not a write-frequency measurement.

The hardware bridge is not necessarily limited to the CLI default. UG1003-
1.0E §1 reports JTAG tests up through 15 MHz and §3.1.4 defines a frequency-
setting API. Its general chip datasheet UG1000-1.0.2E reports 120 kHz–30 MHz
overall clock range. The broader generic capability is not evidence of
actual 30 MHz JTAG operation or guaranteed board-level clock margin.
The intersection of the JTAG-specific tested upper rate and the FPGA's
revision-A minimum is 15 MHz **nominally**, not a physical validation.
SUG502 GUI chapter lists GWU2X's default and does not demonstrate that the
required setting is selectable or effective on the actual cable.
No new GUI or alternate transport is authorized.

## 2. Offline actual-source fault injection (not a real USB test)

Recovered exact v1.2.0 source from R70 and verified Git blob SHA-1s. In a
temporary directory the audit extracts the original setClkFreq() and
xfer() C++ methods, compiles them against an entirely fake local USB API,
and runs 16 nominal-frequency/boundary cases, 4 clock-transfer fault cases,
and 6 read-transfer fault cases. There is NO libusb linkage, hardware,
nonvolatile operation, real programmer, or bitstream input. The stub
imposes a finite call guard for the zero-progress reception scenario.
Reproduce:
`python audit_clock_transport.py <R70-loader-directory> <R70-source-receipt.json> <R79-inventory-zip> <R80A-readonly-zip> [<pinned-upstream-source-directory>]`

Actual pinned v1.2.0 C++ and current upstream source snapshot (see hashes
in clock-audit.json) each produce identical results for all 26 controlled
cases (52 executions total). Key witnessed behavior:

- Reported clock is calculated from requested rate and integer divider,
  not measured or read back from the bridge. The method first prints its
  calculation and caches it after transport indicates success.
- A fake OUT transfer that returns success with only one or zero bytes
  still produces a successful nominal clock result. Negative OUT error
  is detected. This is because actual_length is not checked on OUT.
- A fake intermediate status-endpoint error is ignored if the next input
  call succeeds; repeated zero-byte successful input calls hit the fake
  guard with no progress. Actual code has no overall no-progress bound
  in that read loop. USB timing/availability is neither measured nor
  asserted; fault cases are injected, not observed on the owner cable.
- The checked SRAM functions do not explicitly change the clock; the
  separate hard-coded frequency changes in Gowin-specific code are not
  proof of an automatic SRAM transfer speed change. Clock-burst activity
  and USB throughput are distinct and neither is inferred from the
  printed nominal rate.

Upstream master was fetched at exact commit
501a0daa0dd092f6b3a010128197c7bd99ab565d, with exact blobs
cb2a55f3c9daedda4d7cf18921941691fecb9438 and
d0e42e50029f692ca0a6aa67b839b5c34a29c152. The xfer and clock methods have
minor stylistic changes but the same observed failure handling. writeSRAM()
is byte-for-byte identical to pinned v1.2.0 function (including the R79
finalization/CRC concern). Updating to this master snapshot does not
resolve these demonstrated issues; no pull request was installed.
PR #700 is still shown open in the retrieved listing; its actual diff
cannot be retrieved by web tool, no claim about its correctness.

## 3. Decision and recovery boundary

R84 resolves why the CLI request and observed setting differ, not how to
safely load a different image. Stock reload R75B does not demonstrate
recovery from different SRAM, and stock R80A read-only preflight tells
nothing about actual programming success. Do not switch to a generic
SRAM verify/read operation solely because generic CLI help lists it.
Exact GW5A-25A operation availability and supported verification details
must be established by manufacturer/device-specific docs; the published
GW5A-25 family operation table does not list general SRAM read or combined
program/verify as available operations for that family.

Future practical route: obtain manufacturer confirmation of supported
temporary SRAM operation on the exact onboard bridge and confirmed
silicon revision, actual active TCK requirement, documented status-bit
semantics and recovery procedure (including interrupted operation).
A dedicated development fixture could independently instrument the
effective clock and recovery; do not ask the owner to alter their console.
No automatic retry, alternative tool, flash, OTP, driver or user test.
Only an independently qualified stock-only volatile rehearsal, with
separate owner approval, could reduce the remaining recovery uncertainty.
No custom firmware released. The prior support questions remain unsent;
see updated concise handoff below.

## Sources

- https://cdn.gowinsemi.com.cn/SUG502E.pdf#page=56 (SUG502-2.3E, 4.6)
- https://manualzz.com/doc/87891427/gowin-programmer-user-guide (2.4E mirror, 4.6)
- https://cdn.gowinsemi.com.cn/UG1003E.pdf (UG1003-1.0E, §§1,3.1.4)
- https://www.mouser.com/pdfDocs/GWU2XDatasheet.pdf (UG1000-1.0.2E, §1.2)
- https://manualzz.com/doc/87891466/gowin-arora-v-25k-fpga-configuration-guide (UG714-1.0.4E, 3.4)
- https://manuals.plus/m/c6fe530b551c79c997a952b7f654a11ecbdd478c53787b3e00a6a80f0041bb1f (SUG502-1.9 device table; corroborating earlier edition)
- https://github.com/trabucayre/openFPGALoader/tree/501a0daa0dd092f6b3a010128197c7bd99ab565d
- https://github.com/trabucayre/openFPGALoader/pulls (PR #700 listing; not qualified)
