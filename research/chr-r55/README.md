# CHR-R55 — Windows GWU2X driver confirmed, official loader package setup

30 December 2026. Owner copied real PowerShell output: DEVPKEY_Device_Service for present USB VID_33AA PID_0120 returns WinUSB; Test-Path C:\msys64 returns False; Get-Command openFPGALoader.exe produces no output. This verifies Windows driver binding as reported; it does not demonstrate a successful USB interface claim or JTAG scan. Default MSYS2 path absent, not proof that no alternative install exists. No driver replacement recommended.

## Host-only setup

Use official [MSYS2 installer](https://www.msys2.org/) and UCRT64 terminal on compatible 64-bit Windows 10. Follow its normal update procedure (pacman -Syu; restart terminal if prompted; repeat as needed). Use the repository-managed package: pacman -S mingw-w64-ucrt-x86_64-openFPGALoader. This is preferable to installing an unsigned local upstream build or replacing WinUSB. Disconnect Chromatic during setup. Only PC software is installed. Record pacman -Q mingw-w64-ucrt-x86_64-openFPGALoader, openFPGALoader --version and sha256sum /ucrt64/bin/openFPGALoader.exe. Do not run detection or other commands until matching package/source identity verified. No change to signature enforcement.

The [MSYS2 package index](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-openFPGALoader) presently lists 1.2.0-1, package SHA256 25db574b01eb6efba40175538f3970200cf6f803df57f503d7cf44e3a3d55e5b. This is archive metadata, not executable hash. Package may update; don't assume matching version. Binary not acquired or executed in research environment. The R54 v1.1.1 audit remains preserved.

## v1.2.0 source follow-up

Upstream tag v1.2.0 resolves to befbab4f646207dbaf1daf8b144dd980ad283dd5. Source audit (Git blob IDs):
- src/cable.hpp be163ef6482988eb3a457a1c5655ae8834628e0f, line 122 still gwu2x 33AA:0120.
- src/main.cpp 2fed5fb58ba1a7ffade4d0e62d3a3dc0c4464329 lines 425–474: JTAG construction, ID display, detect early-return before programming dispatch.
- src/jtag.cpp 2b528c783670e2f9703750b2c32259df44e3b206 lines 233–313: TAP reset and ID scan, then TAP reset; no storage programming requested.
- src/gwu2x_jtag.cpp 764abad0f48c898583a580c98c4128db6ab73a76 identical to v1.1.1, USB open/claim and GPIO config active.

This is source review, not a full binary qualification or electrical safety demonstration. Next active scan remains separately gated, no cart, exact board identity and version provenance, owner consent before active JTAG traffic. No ROM, FPGA, SD or save writes. USB01 enumeration plus WinUSB binding confirmed; USB02 not yet tested, USB03–08 blocked. Integrate scan into existing R01 once setup is qualified, no new driver invention.
