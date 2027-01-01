# CHR-R97 — FPGA synthesis-only experiment
**BUILD ONLY; keep Chromatic disconnected. No hardware-qualified firmware.**

Extract the ZIP to a fresh folder. Run Start-R97-Synthesis.cmd; wait until all four cases finish (or a baseline failure stops the batch). Run Collect-R97-Evidence.cmd from the same folder. It creates one uniquely named evidence ZIP on the actual Windows Desktop (PS-TEST-01). Share that ZIP, not the source folder or a bitstream. Use the same Windows account as the build. Do not change ACLs.

The four clean, pinned checkouts use the R95 source/compiler identity and settings. Only the final build Tcl command changes to run syn in the baseline; the other three each add exactly one isolated RTL change:
- baseline: synthesis-only control.
- crc: existing R96 CRC arithmetic sharing study; not yet HDL-equivalent.
- tmem: distributed RAM inference hint on the original 128x12 declaration.
- line: distributed RAM inference hint on the original 160x16 declaration, shared by both instances. No read/write/clock/reset change.

No assumption that the inference hint is honored or saves BSRAM. Compare the actual hierarchy XML including LUT, ALU, registers and BSRAM. Synthesis is not placement, routing, timing, recovery or hardware qualification. The compiler can choose a different mapping. Do not combine experiments until reviewed. Any mapping change needs read latency and port collision/CDC review and equivalence testing before hardware.

The external AI's claimed measured savings are estimates; its upstream comparison conflates Shiny Relay 18.36 with stock ModRetro. No unverified synthesis flags, replicate_resources off, hierarchy locking, SDP conversion or UART change are used. Keep original replication, IOB, SDP settings. A separate optional CLI control (`python build_r97.py control`, from this directory) reproduces the reported Shiny Relay placement 3/route 2 recipe with unchanged RTL; not part of the default batch and should wait for review. It is a full build, NOT a flash operation.

All reports are review-required. No recovery or feature equivalence is claimed. The default Windows launcher needs Git, Python and the same owner-verified Gowin executable already used for R95/R96; the local source is fetched from the pinned public upstream repository. No ROMs, saves, or firmware are included in this ZIP. The collector only includes allowlisted report/log types under the selected R97 session and a SHA256 inventory. Review evidence before uploading.
