# CHR-R86 — distinguish PCB, die and firmware identity; qualify observation

**Hardware hold retained.** No user action, developer-board access, new
firmware, programmer or driver change, configuration transfer, USB or
cartridge access, or manufacturer contact performed. Stock 18.14 baseline
and exact R76/R09 candidate remain preserved. CHR-USB03–08 remain locked.

## 1. Direct revision evidence from official source

Pinned ModRetro MCU main at commit
63ed3b62b16768ad2415c9e3b865b438ca40fcc6 (commit title Publish v4.6).
Four files recovered byte-for-byte, verified against the Git tree; see
identity-observation.json for exact Git blobs. This identifies the public
source, not the owner's actual installed MCU version.

The exact pinned R73 stock system_monitor.sv is verified as Git blob
3a4dd41a200936095a87cae98665438868d4e175. The existing R76 candidate monitor
matches its prior source-audit SHA-256; both retain the PCB flag derivation.

Native FPGA source describes VERSION_DET=1 as original and 0 as revised
PCB. MCU fpga_rx.c handles both AA and LiPo voltage observations, and the
source comments identify the original PCB as 100-0171_06 and revised PCB
as 100-0843-02. The transport distinction is used in voltage calibration.
It cannot independently identify the die revision or confirm the owner's
actual board strap. No console data solicited. The existing owner profile
(later model, official ModRetro rechargeable pack) is unchanged.

The serial-number menu reads an MCU-provisioned device serial string.
Neither this path nor the FPGA-version UI proves which Gowin die revision
was installed; no public mapping from serial to die revision established.
The manufacturer may be able to correlate its production records.
Gowin DS1103-1.1E §4.2 figure 4-3 note 2 defines the fifth character of the
chip date code as the device version, distinct from PCB part number or
firmware version. Do not request console opening to access the marking.

## 2. Native version observation, not physical attestation

Official FPGA stock monitor contains fixed firmware version constants
18.14; the existing R76 candidate source declares 0.8 (debug). These are
firmware identifiers, not electrical or configuration verification. The
MCU firmware details UI stores received version information and creates a
label from it only when the cached label does not exist. A later received
version changes stored state but does not independently refresh that label.

An offline C harness extracts the actual public MCU version decode,
Firmware_Draw, Firmware_SetFPGAVersion and Firmware_OnTransition routines.
Only local memory-backed fake widget functions are linked; no ESP firmware,
drivers, serial API, USB or physical device. It exhaustively checks all
65,536 possible 16-bit *local input words* against independently calculated
version fields (not 65,536 valid firmware versions or hardware trials).
Five UI observations were asserted:

| Local mock state | Actual extracted renderer label |
|---|---|
| Stock identity, new details view | v18.14 |
| Changed identity, same details view | v18.14 (stale) |
| Recreated details view | v0.8 (dbg) |
| Stock identity restored, same view | v0.8 (dbg) (stale) |
| Recreated details view after restoration | v18.14 |

The mocked transition invalidates/deletes widgets in memory. It is not
real LVGL timing, real UI execution on Chromatic, FPGA-to-MCU communication
or a test of the owner's installed MCU build. Public source demonstrates
why a single retained screen label alone cannot establish fresh identity.
R75B's owner-observed normal disconnected boot, repeated 18.14, USB return,
and R80A read-only identification remain meaningful evidence; this audit
does not retroactively invalidate them. It does not establish complete
flash equivalence or differing-SRAM recovery.

Reproducible offline with Python 3 and gcc:
```
python audit_identity_observation.py <pinned-MCU-source-root> <R73-stock-system_monitor.sv> <R76-candidate-system_monitor.sv> <R76-source-audit.json>
```
Run twice, JSON exactly equal. Raw source copies, private logs, firmware
and device identifiers were not committed.

## 3. Recovery decision

ModRetro's official firmware updater support page describes normal
firmware updates with a powered, responsive console. It explicitly notes
that automatic version detection may be unavailable on some computers.
It does not document qualification of interrupted temporary FPGA
configuration with the exact board/bridge/revision combination. The
current official updater and any new beta release are NOT substitutions
for the preserved 18.14 baseline and have not been downloaded or run.

R85 confirmed independent community precedent but not identical hardware
or failure recovery. R86 adds the specific PCB identifiers and identifies
why the menu/serial number cannot settle the die revision and why a
display label should not be the sole recovery observation.

Do not repeat stock scans or build more diagnostic packages solely to
clear a gate for which no new evidence exists. The finite open questions
for the manufacturer are:
- Can the console's PCB and Gowin silicon revision be confirmed against
  production records or via a manufacturer-supported nondestructive method?
- Is a supported temporary configuration and restoration workflow available
  for the exact console, including interrupted operation? What independent
  confirmation of stock restoration does the manufacturer recommend?
- Can the manufacturer clarify the clock and status interpretation raised
  in R84, for that exact onboard bridge and silicon?

No support request sent. No need to share the console's serial publicly.
A manufacturer response, or properly qualified separate development
fixture, is needed to resolve the remaining hardware-specific evidence.
No firmware release authorization follows this offline work.

## Sources

- https://github.com/ModRetro/oss-chromatic-console-mcu/tree/63ed3b62b16768ad2415c9e3b865b438ca40fcc6
- https://github.com/ModRetro/oss-chromatic-console-fpga (pinned R73 monitor; R76 candidate source-audit receipt)
- https://cdn.gowinsemi.com.cn/DS1103E.pdf#page=97 (DS1103-1.1E §4.2 figure 4-3 note 2)
- https://support.modretro.com/en_us/welcome-to-chromatic-system-settings-SkHcfgu0Zl
- https://support.modretro.com/en_us/chromatic-firmware-updater-ryhoYnzCx
- https://support.modretro.com/
- R75B, R76, R78, R80A, R84 and R85 retained project evidence.
