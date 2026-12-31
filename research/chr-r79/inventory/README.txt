CHR-R79 - OFFLINE TOOL INVENTORY
1. Physically unplug the Chromatic from USB and keep it disconnected.
2. Extract the ZIP and run Start-Inventory.cmd.
3. Type DISCONNECTED INVENTORY.
4. Upload the single CHR-R79-Programmer-Inventory-*.zip created on Desktop.
This uses the known Gowin installation only; it lists/hashes official
Programmer EXEs and captures programmer_cli.exe --help if uniquely present.
No JTAG scans, driver changes, programmer operations, firmware files, or
compilation. If the CLI is missing or ambiguous, the inventory reports that.
No existing files deleted; outputs stored under a new evidence directory.
