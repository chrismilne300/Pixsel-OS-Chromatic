# CHR-R59 — physical GWU2X FPGA identification PASS

30 December 2026. Owner-uploaded terminal transcript SHA256 542b9a9ea67c36c637e1fc901ac04ed51310d210d61ede957c2d33ca35b604de. Same package/executable hashes as R58. Final command shown: openFPGALoader --detect --cable gwu2x. Final output:

    User requested: 6000000 real frequency is 6000000
    index 0:
            idcode 0x1281b
            manufacturer Gowin
            family GW5A
            model  GW5A-25
            irlength 8

Matches R57/R58 expected device ID 0x0001281b and official FPGA project target GW5A-25A. One device shown. Physical JTAG identity observed; no exit code captured, no independent device access. USB02 **ID observed PASS**; stock boot recovery observation still required. USB01 enumeration and WinUSB binding PASS.

Important transcript hygiene: full terminal transcript was apparently pasted into shell, yielding repeated Bash command-not-found/syntax errors and two unintended default-loader invocations: No cable or board specified, unable to open ftdi device -3, JTAG init failed. These are not the successful GWU2X scan and not evidence of a failed GWU2X path. No programming success, bitstream argument, SD access or cart interaction reported. Cannot infer complete machine state from transcript. Do not paste logs into terminal; paste only single intended command. No more JTAG commands until owner confirms stock boot after normal power-off/disconnect/power-on. Keep cartridge slot empty for that check. No reset/flash options.

Next: verify stock console normal boot, then integrate the bounded detection command into existing R01 Windows tool with exact version/hash/USB/confirmation checks. USB03 temporary FPGA loading remains blocked: guarded FPGA source in R52 needs build, CDC/electrical review and exact recovery qualification, separate authority. No firmware update, cartridge writes, physical sector reads, file transfer or new ROM list. Existing Kaico SD routines and Pixsel Link retained.
