# PIXSEL OS Chromatic — CHR-R96 FPGA build-only study

**Owner instruction:** Extract the whole ZIP. Keep the Chromatic disconnected.
Double-click the top-level Start-Build-R96.cmd (experiment A). Allow it to finish;
R95 took ~38 minutes and A may take longer or fail. Then close the build window and
double-click Collect-R96-Evidence.cmd. Upload the single timestamped ZIP from the
Desktop. No administrator mode needed for a normal build; if an existing session
was built elevated and access is denied, collect using the same Windows account
at the same elevation. Do not change permissions. Do not install any build output.

## Experiments
- A (default): pinned R95 source/config unchanged; existing upstream Tcl override
  GOWIN_PLACE_OPTION=1 instead of 2 (routability-first). All other options held.
- B (only after review of A): separate fresh pinned copy, place=2 as R95, change
  exactly Replicate_Resources true to false in the process JSON. May reduce
  resource duplication, or hurt timing/routing. Run the repository's
  Start-Build-R96.cmd B from Command Prompt only when directed.

Both use original source commit f38b41dc689741e7a51eb4917077999e754c0600,
tree and MiSTer pins, R95's verified tool hash and 91 FPGA / 16 build / 34 R94 input
pins. The original source, R95 session and original gameplay code are unchanged.
The runner audits actual emitted options and records the one config change plus
file hashes, if any. It creates a fresh session each time. It never accesses a
device, programs flash/SRAM, builds the MCU, removes features, or modifies
timing constraints, physical pins, recovery options or RTL. All output is
unqualified even if the process reports success.

R95 had 2,233 unrouted nets, 21,967/23,040 logic, 11,312/11,520 CLS, 55/56 BSRAM,
and unresolved clock-relationship warnings. A/B must first reach routing with no
unrouted-net errors and provide bitstream, timing and pin reports for independent
review. No passing build guarantees timing, pin compatibility, gameplay or recovery.

## Evidence collector
PS-TEST-01 collector defaults to latest CHR-R96-fpga-* session. It includes the main
build receipt, config change receipt, scoped build logs, known Gowin reports and
SHA-256 index; excludes firmware binaries, raw ROMs/saves and unrelated files.
Missing files are reported (e.g. early build failures). It rejects unexpected links
inside the evidence tree and does not upload anything. Review the ZIP before
uploading; logs may include local tool/source paths. The Python one-click launcher
uses the Python installation already required by the build. An optional PowerShell
implementation is supplied for manual use; Windows execution policy is not changed.

## Findings and limitations
Agent source comparison: stock v18.14 and Shiny Relay instantiate the same
usbuvcuart_top composite USB core. Its source matches after stripping line
comments and blank lines. The external AI's proposed wholesale USB replacement
and numerical LUT savings are unverified. Exact enabled design list increased
from 84 to 91: link_net_cdc.v, cart_engine.v, cart_xs.v, ramcart.v, net_window.v,
net_window_dpram.v, boot_rom_alt.v. Five associated hierarchy rows total 4,108
LUT and 10 BSRAM, not a measured net increase. FlashGBX is not a drop-in
replacement (different ownership and emulator lockout). Do not shrink buffers,
remove write transactions required by gameplay or cut wireless/link functionality.
A CRC-sharing research candidate is separate from these builds.

R96 trials are compiler-only, no demonstrated FPGA resource savings or firmware
qualification yet. Linux tests use pinned config/Tcl and owner R95 failure-log
fixtures; Tcl set_option is mocked, not actual Gowin. No Windows compile or
hardware was performed here. Keep the existing stock recovery and R95 records.
