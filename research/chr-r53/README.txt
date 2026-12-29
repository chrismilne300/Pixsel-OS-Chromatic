PIXSEL STUDIOS - CHROMATIC USB DIAGNOSTICS R01
============================================================

Windows 10/11, Windows PowerShell 5.1; no administrator rights or
additional software should be necessary for USB inventory.

1. Extract the ZIP to a folder on your Windows PC.
2. Power the Chromatic off before removing the Kaico. Leave its
   cartridge slot empty for this first test.
3. Connect the Chromatic by USB and power it on normally.
4. Double-click Start-Diagnostics.cmd. Choose A (or press Enter).
   For a stronger identification, choose C and follow the USB
   disconnect/reconnect prompts.
5. The result is saved in your PC's local app data:
   %LOCALAPPDATA%\PixselStudios\ChromaticDiagnostics
   Choose Y when offered to open the report folder.
6. Upload the generated CHR-USB-R01-...json to our chat.

The launcher uses a process-only PowerShell execution policy, not
a machine-wide policy change. It does not install software.

STAGE 01 reads existing Windows Plug and Play information only.
STAGE 02 reports whether openFPGALoader.exe is already on PATH
without executing it. It does not establish FPGA communication.
STAGES 03-08 are visible but locked pending safe qualification.
Do not use a serial terminal, flash updater or third-party cart
tool on the Kaico as part of this release.

No application-level USB payload, serial open, JTAG access, SD
read, FPGA load, cart writes, ROM or save modifications. Windows
normal USB enumeration still occurs. A report is written to the
PC only. The report strips USB instance serials and does not
inventory unrelated Bluetooth/USB devices, user names, or saves.

EXPERIMENTAL: Windows execution is not yet qualified on the
owner's PC. In this Linux workspace no PowerShell runtime was
available. Static checks and packaging are not real USB tests.
A Windows synthetic self-test can be run with -SelfTest.
A noninteractive inventory output can be obtained with
-InventoryOnly. Neither performs cartridge operations.
