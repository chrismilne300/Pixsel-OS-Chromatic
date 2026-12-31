PIXSEL STUDIOS - CHR-R75B / DIAGNOSTICS R08
ACTIVE STOCK RELOAD ONLY. ONE ATTEMPT. NO BITSTREAM FILE.
Research, not vendor certification. An interruption or failure to restart
is possible. Do not proceed with a non-stock device, unknown FPGA version,
low/damaged/unusual battery pack, or unexpected behaviour.

1. Keep the Chromatic USB unplugged and cartridge slot empty. If necessary
   power off before removing the cartridge. Use the same official pack.
2. Extract the ZIP to its own folder. Run Start-Stock-Reload.cmd.
   The script asks you to check normal stock boot (18.14) with USB unplugged.
3. Switch OFF, connect USB to the PC, switch ON. Close other FPGA tools.
   When prompted enter STOCK RELOAD ONLY to authorize one detect preflight
   and one no-file stock reload. Watch the screen, leave cable and power
   unchanged until the script instructs otherwise. No retry on any issue.
4. Answer the questions truthfully. Look for a real visible restart and
   return to normal; don't report YES if you didn't see this. Check FPGA
   18.14 while still connected, before any physical power-cycle. If the
   version is unavailable, press Enter and stop on HOLD, not an update.
5. Only after the script tells you, switch OFF, unplug USB, switch ON
   normally, and check version/boot again. Upload the single new
   CHR-R75B-*.json report saved in
   %LOCALAPPDATA%\PixselStudios\ChromaticDiagnostics.

The script fingerprints the exact already-installed executable/package,
checks stock USB and programmer identities, reserves a persistent one-shot
marker, makes a timed ID preflight, then checks same Windows PnP instances
before the fixed no-file reset dispatch. It requests no flash write,
erase, dump, file programming, or cartridge/SD commands. A parallel
Windows PnP inventory sampler observes stock composite presence; sampling
can miss short interruptions. The loader does not acknowledge successful
reload independently. A zero exit alone is not success. Either a stock
USB disappearance/reappearance with the JTAG link still present, or
owner-observed visible restart/return, plus all post conditions, is
required. If no restart is observed the result is INCONCLUSIVE, not pass.

The one-shot marker is intentionally retained even on error. Do not delete
it, rerun, load experimental firmware or attempt generic recovery commands.
Any anomaly: switch off/unplug normally if safe, stop, and report.
If tool termination is unconfirmed, no more tools; report and wait.
USB03-08 remain locked. No R07 candidate supplied.

Offline SelfTest: in PowerShell use .\Stock-Reload-R75B.ps1 -SelfTest.
It never touches a device, runs a loader or reserves the real one-shot marker.
