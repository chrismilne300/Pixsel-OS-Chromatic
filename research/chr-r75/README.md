# CHR-R75A — stock normal-boot and detect rehearsal

**Pending real owner observations. Hardware remains HOLD for USB03–08.**
CHR-R74 established offline integrity of stock/R07 files. CHR-R75A
does not load either file or invoke the no-file JTAG reload. It checks
the stock boot and version before and after the existing detection-only
procedure, using the owner's later model and official rechargeable pack.
The exact hardware revision remains unverified. No new build needed.

## Procedure

1. With the USB disconnected, switch off normally, remove any cartridge,
   and boot normally with the slot empty. Observe whether stock operation
   is normal and report the FPGA version if readily visible. Prior known
   version is 18.14; any different or unavailable version is HOLD for review,
   not a reason to update it. If anything abnormal occurs, stop.
2. Use the already-issued R03 package, extracted in its own directory.
   Start-Diagnostics.cmd, then U, then F. With the empty slot, close other
   FPGA tools; follow the existing on-screen connect/power and consent
   instructions. Enter EMPTY SLOT SCAN for one scan only. Never supply a
   bitstream or run another programmer. Do not retry any error or timeout.
3. Follow the scanner's instruction to switch off, disconnect USB and
   turn on normally with the slot empty. Answer YES only if genuinely
   observed normal. Check the stock FPGA version again if readily visible.
   If absent or changed, stop; do not update or attempt recovery.
4. Send only the fresh CHR-USB-R02-*.json report from
   %LOCALAPPDATA%\PixselStudios\ChromaticDiagnostics and owner observations:
   FPGA version before/after, normal boot before/after, same unit, USB
   unplugged for both stock boot observations, empty slot throughout, one
   scan only, anomalies, and confirmation of official pack.
   Do not send another firmware file or compilation output.

R03 zip SHA-256:
a78e8421afc587b35f59b6186a87b94e55dc2a821ca0c00fbfef28840107bfc3
Retained Scan-R02.ps1 SHA-256:
924072b78575f00d9b2a12f556895bb9c8c92ac0be01f356941fc6fa1d3936c6
The zip's scanner bytes match the retained local scanner exactly. The
script's exact existing executable and archive fingerprint checks, single
link/composite gate, active-ID-only invocation and process timeout remain
unchanged. This is not passive JTAG: the scan touches the TAP, but does
not pass firmware or flash operations to the loader.

## Offline classifier

    python test_stock_rehearsal.py
    python classify_stock_rehearsal.py receipt.json owner_observations.json

49/49 synthetic cases pass, including success only for complete consistent
evidence, missing data, wrong hash/identity/version, timeout, bad exit and
unexpected inventory. This tests the classifier, not the physical device.
No synthetic record is presented as owner evidence; the offline classifier
is not a programmer launcher. Translate observations faithfully, do not infer
unreported booleans. Receipt timestamp correlation is not proof of
authenticity or freshness; review the actual run context as well.

Normal switch operation alone cannot prove all internal rails discharged,
exact installed flash equality, or whether a modified SRAM design could
recover. The scanner only confirms ID and the owner's reported boot state.
No electrical, physical strap or USB isolation gates have been waived.
CHR-R75B (exact no-file reload) remains separately gated pending review of
R75A and the recovery/reset risks; this is not approval to execute it.
No new device operation performed by this checkpoint.
