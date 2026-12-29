# CHR-R53 — unified Windows hardware diagnostic R01

2026-12-29. Parent a459ade995a5f7e720140d5860aa26a57b4b1b06.
Chris requested all eight hardware test stages in one Windows tool.
This is a PC-side diagnostic harness, not a new firmware or live SD driver.

The package contains a double-click CMD launcher, a readable Windows PowerShell 5.1 script, and instructions. Local reports reside in the PC LocalApplicationData folder; only known Chromatic and GWU2X VID/PID records are emitted, with instance suffixes and arbitrary friendly names omitted. Normal Windows enumeration is not a raw USB protocol test. Use an empty cartridge slot, remove cartridge only while powered off. No automatic uploads.

- 01: identify Windows PnP interfaces 374E:0101 and 33AA:0120; compare disconnected/connected snapshots optionally. These IDs are from owner's real screenshots; PnP metadata reads documented by Microsoft.
- 02: detect existing openFPGALoader.exe on PATH and read file version metadata without executing it. Communication untested.
- 03: actual volatile load/recovery blocked until exact bitstream and safety qualification (R52).
- 04: physical fixed-map access blocked.
- 05: actual SD sector read blocked (Kaico physical mode, integrity gate).
- 06: live directory listing blocked; no fake/cache list.
- 07: actual ROM retrieval blocked.
- 08: transfer to cartridge blocked; separate write approval required.

No serial open, JTAG, temporary FPGA load, raw disk handle, cartridge/SD/save operation, driver install, firmware upload or persistent firmware change. The CMD launcher uses a process-scoped PowerShell execution policy; no machine policy change. Report files are the only planned writes.

Windows PowerShell runtime unavailable in this Linux workspace. 25 source/archive inspection checks passed, not a Windows runtime test. 18 synthetic PowerShell self-test assertions are built into the launcher startup, with a Windows CI workflow for parsing and execution if GitHub Actions permits. No device present in runner. See receipt.json. The first owner run provides actual USB enumeration evidence (or failure), not actual SD read.

Source docs:
- https://learn.microsoft.com/en-us/powershell/module/pnpdevice/get-pnpdevice
- https://learn.microsoft.com/en-us/powershell/module/pnpdevice/get-pnpdeviceproperty
- https://learn.microsoft.com/en-gb/windows-hardware/drivers/install/devpkey-device-hardwareids

Portable ZIP SHA256 c3c72a63a6fb8d1e6c00703a0bd4670cad6e9799bdcca18806400919fe2003b2.
