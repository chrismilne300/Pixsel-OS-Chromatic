CHR-R80A - Official stock v18.14 volatile SRAM rehearsal
Do NOT load any custom .fs or .bin file.
1. Extract the whole ZIP. Leave the Chromatic OFF, USB disconnected and cartridge removed. Use a charged official rechargeable pack. Close other programming utilities; unplug any other FPGA cables.
2. Ensure the exact official V18_14_14d4d7ba30da12477dd8f0af739b6e5ef7653805.fs already downloaded is in your Downloads folder. Do not rename or substitute a different file.
3. Double-click Start-Stock-SRAM.cmd and follow the prompts (normal unplugged boot, then OFF/connect USB/ON, preflight reads).
4. The script will ONLY offer STOCK SRAM ONLY after exact executable and stock file hashes, single target ID, expected cable, UserCode and healthy raw status are confirmed. This is optional active stock-only SRAM programming, not a flash update. Keep power and USB stable while the tool runs. If unexpected behavior, do not retry. The program has a bounded timeout; if termination cannot be confirmed, do not unplug during transfer; seek assistance.
5. If all checks pass, observe the restart, read stock FPGA version, switch OFF, unplug USB, then switch ON and check stock again. If any check fails, follow the stop instructions; do not improvise or retry. Persistent one-shot marker protects the programming attempt.
6. Upload the one CHR-R80A-Stock-SRAM-*.zip created on your Desktop. No need to manually find individual files. Do not upload the local copied stock file. Keep the Chromatic disconnected afterward.

The script is not a proof of physical electrical behavior, complete SRAM readback, flash equality, or recovery from custom firmware. No custom firmware is qualified. Vendor output grammar is derived from manual examples, not this device; unexpected formatting stops the procedure before loading. No driver changes, firmware on persistent flash, OTP operations, cartridge/SD commands or additional downloads.

R80A correction: GWU2X reported its documented 1.33 MHz default. The requested CLI setting remains unchanged. The actual exact cable endpoint and 1.33 MHz clock must match every stage. Same persistent R80 one-shot lock is retained. The prior R80 was blocked before any stock SRAM request. Reconnect once for this new session; do not rerun R80.
