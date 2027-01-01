# CHR-R89 — External review reconciliation and verification recovery
2027-01-01. Parent R88 9e5e3891988739d14538a96525eea174ce0c5809. Offline source audit only. No firmware generation, programming, device calls, physical tests, or authorization. USB03–08 remain blocked.

## Already-used later-board baseline
External suggested Fred Emmott `fe-v18.14` resolves to `dced03649d4f5accd95847531180d1219d0ba937`, exactly the `fork_reference` commit in R76 Build-Manifest-R04.json (blob 0eb0bc3e38a6cbc9c184a2c0661ff7769c962d15). This is not a newer baseline. Pinned fork README blob 55ff6e153f99f0f6d5c190dc49dbba66283f7132 describes a USB vendor bulk endpoint plus a physical-cart bus multiplexor shared with the emulator; it is not evidence of an internal PSRAM virtual cartridge. Root LICENSE blob f288702d2fa16d3cdf0035b15a9fcbc552cd88e7 is GPLv3, not the claimed MIT/Apache root license. Stock reference commit `a01aa375147943cbcd4a41f41585220d55e0c28a`. Do not replace current source with an unrelated older board implementation.

## Fresh comparison of eight requested signals
Pinned stock and fork evt1_x2.cst contents are identical (Git blob 5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c). Compared exact top.v declaration lines in stock (fa60189ec47c85caad67815f07bdb326cfab59cf), fork (3092211dcf0b5b713b261d0a7634f26cf8c0918b) and R76 patch (faddcf83300c0726dd0acd3ea5a5c377b3bf1692). All eight declarations match in all three. Both upstream constraint files contain each signal. Counts below are matching constraint lines, not independent physical resistor checks. All six non-cartridge signal-reference lines (trimmed) are identical stock vs candidate. The R76 cartridge_interface.v patch is byte-identical to the stock source (blob 3c57ff59b16706f2a5bf4474582ebc7b3d554170), but its top-level cartridge-power and shifter-control outputs are explicitly overridden inactive, not allowed to follow normal cartridge operation.

| Signal | Direction | Equal declarations | Stock/fork CST matching-line count | R76 treatment |
|---|---|---|---|---|
| CART_PWR_EN | output | Yes | 1/1 | Intentional inactive isolation override |
| CART_CTRL_OE | output | Yes | 1/1 | Intentional inactive isolation override |
| LINK_CLK_DIR_LV | output | Yes | 1/1 | Stock signal-reference lines unchanged |
| LINK_SD_DIR_LV | output | Yes | 1/1 | Stock signal-reference lines unchanged |
| VERSION_DET | input | Yes | 2/2 | Stock signal-reference lines unchanged |
| VERSION_DET2 | input | Yes | 2/2 | Stock signal-reference lines unchanged |
| DISPLAY_ID | input | Yes | 2/2 | Stock signal-reference lines unchanged |
| CHG_EN_FPGA | output | Yes | 3/3 | Stock signal-reference lines unchanged |

R78 actual P&R evidence established 125 matching pin rows and 223 verified explicit CST attributes; R82 netlist evidence established stock and diagnostic CHG_EN_FPGA logic high. These do not prove board voltage, charging behavior, inactive state before GOE, actual PCB version, or pin safety during interrupted programming. R88 notes missing per-pin pull constraints for the two cart enables and unverified physical board pulls. No schematic or electrical guarantee obtained.

## Recovered HDL verification, not a new execution
R76 OFFLINE-TEST-RECEIPT.json (blob 381c6ecbb5a32caccbfc6ec9730916245effb381) records successful HDL and Windows jobs on pinned workflow run 53040332293. Three actual HDL testbenches already present: identity, reset and transport. Identity receipt reports 65,536 opcode/argument combinations and 187,386 asynchronous edge isolation checks; reset receipt includes USB hold, reset-loss, MCU boot and idle pin checks; transport receipt includes independent status combinations, endpoint isolation, backpressure and reset handling. R78 netlist checks supplement these. No fresh HDL run here (local execution environment has no Icarus/Verilator/Yosys available); no claim of full-board behavioral simulation or encrypted PHY equivalence. Reuse existing suites; any expanded HDL qualification must target actual uncovered charger/board behavior rather than another synthetic replay of already-covered checks.

## Recovery limitations
Official [ModRetro updater support](https://support.modretro.com/en_us/chromatic-firmware-updater-ryhoYnzCx) says it attempts version detection, notes known detection problems on some PCs, and fetches current updates. Normal detection does not establish restoration from a differing or interrupted configuration, guaranteed exact 18.14 reinstallation or actual hardware revision coverage. Different version tag remains necessary identification evidence, not guaranteed recovery. R88 correction stands: pinned GW5A external flash dump actively resets/clears SRAM and uses GW5A configuration SPI, not a generic user bridge bitstream; complete backup/layout and physical state still unqualified. UG714 version-A JTAG clock discrepancy remains unresolved.

## Reuse priorities
1. Keep pinned v18.14 stock/fork and R76 isolated candidate protected. No new firmware load.
2. Virtual cartridge/PSRAM: ChromatiX and ChroMagic are architecture references, not drop-in later-board compatibility. Preserve exact stock board power/charging functionality; verify actual hardware-specific inputs and resets independently before integration.
3. Kaico: recover existing R43–R49 evidence rather than assume there is no prior driver investigation. R49 records owner stock-menu capture and modeled behavior; direct physical SD sector reads have NOT been demonstrated; exact non-writing path is unresolved. PXR15A boot is cartridge/homebrew execution evidence only, not direct SD access. Keep this thread separate from FPGA qualification.
4. Bluetooth/Wi-Fi: future segregated MCU project; determine actual chip/SDK, shared bus scheduling and upstream licensing before any integration; preserve unmodified stock MCU for identity-candidate research.

## High-value outstanding evidence (not another broad diagnostic)
- Authoritative exact later-PCB revision-to-supported-source mapping and unconfigured/fault-state cartridge/charger electrical behavior, ideally from ModRetro or documented same-revision evidence.
- Gowin or ModRetro confirmation of effective supported JTAG configuration timing for onboard bridge and Version A.
- Exact supported recovery behavior after different volatile configuration, including interrupted operation and USB/charging/reset conditions, without assumptions about an updater.
- No flash readback/backup, custom SRAM load, persistent flash or MCU change requested or authorized here.

No new build or hardware test approved. This research-only checkpoint corrects the proposed external recommendations without treating source equality, HDL results or community reports as real-console validation.
