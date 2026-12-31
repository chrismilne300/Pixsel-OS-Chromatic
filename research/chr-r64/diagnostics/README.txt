PIXSEL OS - CHROMATIC DIAGNOSTICS R04 / CHR-R64
31 December 2026

FIRST RUN: Keep the Chromatic OFF and physically disconnected from USB.
Exit any old Gowin Tcl shell with exit. Extract this ZIP into a new folder.
Double-click Start-Build-R04.cmd. Type DISCONNECTED BUILD STOCK when asked.
Requires Windows PowerShell 5.1, Git for Windows (git.exe on PATH), internet
for the two public source checkouts, and activated Gowin FPGA Designer
1.9.12.04 at C:\Gowin\Gowin_V1.9.12.04_x64\IDE\bin\gw_sh.exe.
If Git is missing, the script stops with stage git_inventory. Do not reinstall
Gowin or change device drivers just to run this script.

The stock build is compile-only. The script retrieves the exact ModRetro
reference and exact MiSTer submodule, checks commits and clean worktrees,
then checks 89 pinned project and source blobs. It uses the maintained
build.tcl with the exact GW5A-EV25UG256CC1/I0 revision A target.
The stock compile may take 5-15 minutes or longer. Wait for the report.
Upload CHR-R64-build-report.json shown at the end, not license files or
unreviewed raw logs. No source files or bitstream need to be uploaded.

Start-Diagnostics.cmd also offers D for all retained R03 menus and B for the
stock build. No FPGA load, cart commands, sector reads or wireless transfers
are enabled by R04. Do NOT load stock build outputs or the FlashGBX fork.
A result STOCK_OUTPUT_PRESENT_REVIEW_REQUIRED is not hardware qualification;
timing, warnings, pin mapping, tool version and output provenance still need
review. The local logs and generated outputs are kept for that review.

The OS and Kaico driver paths remain unchanged. The fork reference manifest
(87 enabled files) is evidence for the next offline phase, not a built or
approved diagnostic. USB03-08 remain blocked. R03 offline O remains
file-only; it cannot demonstrate real media acquisition.
