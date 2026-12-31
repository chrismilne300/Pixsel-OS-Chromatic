PIXSEL STUDIOS - CHR-R77 / DIAGNOSTICS R09
STOCK-PAD / RESET-HARDENED IDENTITY-ONLY BUILD - COMPILATION ONLY

Keep the Chromatic PHYSICALLY DISCONNECTED. This is not an installer,
updater or programmer. NEVER load either generated FS or BIN.
No change to official stock firmware or the retained R07 artifacts.

R76 replaces the fork's cartridge interface with the exact pinned stock
module and restores the stock CART_A output / CART_AUDIN input directions.
Cartridge power, shifter OE, core data and ready remain fixed OFF/zero.
The identity path explicitly includes PHY reset and preserves the common
gate nets for post-synthesis audit. Native charger and PSRAM/QSPI are
unchanged. MCU boot init moved to an internal initialized register. New
identities: PIXSEL-R76-ID, FPGA debug 0.8, bcdDevice 0x0276, USERCODE
50585276 (candidate configuration only, verify from resulting files).
Configuration security and CRC remain enabled. No new timing exceptions.

1. Keep official v18.14 recovery asset in Downloads as for R07.
2. Extract this ZIP to its own folder; run Start-Build-R09.cmd.
3. Type DISCONNECTED BUILD R76 when requested.
4. Wait for synthesis and place-and-route. Compiler is pinned to the
   same Gowin 1.9.12.04 and Git source inputs as R07.
5. Send the new CHR-R77-build-report.json first. The terminal displays
   its full location. No extra stock scans, reloads, or firmware uploads
   until requested for the actual post-build review.

Offline self-tests use only synthetic/known public fixtures. A successful
compile isn't hardware qualification; board electrical, opaque IP,
native QSPI, live configuration identity and recovery gates remain.
USB03-08 remain locked; R07/R09 research firmware not authorized to load.
