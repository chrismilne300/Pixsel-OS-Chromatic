PIXSEL OS - CHROMATIC DIAGNOSTICS R02
Windows PowerShell 5.1, current owner PC with qualified MSYS2 package.
Extract the ZIP into a new PC folder and double-click Start-Diagnostics.cmd.
A: retained R01 passive inventory/reconnect (no device handle).
F: optional FPGA ID test, only with empty cartridge slot and one Chromatic.
Q: quit. Six later physical stages remain visibly locked.

F checks the fixed installed loader and cached archive SHA256 fingerprints
from CHR-R58, exactly one present matching GWU2X with WinUSB and one
Chromatic composite. It requires typed EMPTY SLOT SCAN confirmation.
Only the fixed detection command runs, at most once; no bitstream or
programming flags. The scan is active USB/JTAG traffic, not passive.
Timeout or error: do not retry, power off and disconnect. Confirm normal
boot separately with the slot empty. Use the shown JSON report path in
%LOCALAPPDATA%\PixselStudios\ChromaticDiagnostics. Send JSON to this chat.
No path overrides, installations, firmware loads, cart commands or SD
access. If package cache is absent or changed, scan deliberately blocks.
No firmware version is read from device.

The A option launches unchanged R01 (its report is still R01).
R02 does not prove SD access. It consolidates proven physical ID and
the old inventory workflow in a single launcher. PowerShell tests are
synthetic; real R02 run still needs owner validation. No hardware
writes authorized. Keep original cartridge and firmware intact.
