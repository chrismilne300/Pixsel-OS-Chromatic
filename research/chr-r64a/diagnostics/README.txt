PIXSEL OS - CHROMATIC DIAGNOSTICS R04A / CHR-R64A
31 December 2026

Keep Chromatic switched off and physically disconnected from USB. Extract
into a new folder and run Start-Build-R04A.cmd. Type DISCONNECTED BUILD STOCK.

R04 got through 89/89 source pins and 84 sources; Gowin accepted the actual
GW5A-25A / GW5A-EV25UG256CC1/I0 target, but aborted on the disabled
-gen_text_timing_rpt option. R04A keeps all pins, target, HDL, constraints,
and other options identical; after verifying the pristine checkout and
the exact previously observed compiler hash, it removes exactly one line
from build_options.tcl, only when the pinned config disables that report.
It verifies the original and patched SHA256 hashes. No fallback omissions
or auto-retries. Any other unknown option stops the build.

A new fresh source checkout is used, leaving all R04 files and logs intact.
A successful output still requires timing, warning and pin-map review.
No generated bitstream is approved for hardware. Compilation only.
Upload the new CHR-R64A-build-report.json and, if failed, the two Gowin logs.
No stock firmware update, no device commands, no cartridge or SD access.
USB03-08 remain blocked. Git and Gowin installed in the previous steps
are reused; no further installation needed.
