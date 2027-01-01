# CHR-R98 — Unchanged-RTL routing control
**Build only. Keep Chromatic disconnected. Do not install generated firmware.**

R97 showed that the CRC study saved only 12 whole-design LUTs, the tmem conversion cost 1076 LUTs to save one BSRAM, and line buffers exceeded the logic limit. No R97 RTL experiments are included in this control.

Run Start-R98-Control.cmd after extracting the ZIP into a fresh folder. It fetches the exact pinned Shiny Relay commit f38b41dc689741e7a51eb4917077999e754c0600 and verifies the R95 source and owner-verified Gowin tool pins. The sole on-disk source-tree change is Route_Option 1 -> 2 in the pinned project config; the existing GOWIN_PLACE_OPTION override is set to 3. Replication remains enabled, all original IOB and SDP conversion settings remain, and run all is unchanged. This tests the documented Shiny Relay 18.36 placement/routing recipe against our pinned source, not a claim of reproducing the upstream release bitstream or stock ModRetro firmware.

Allow the full routing run to finish; it may take comparable time to R95/R96 or longer. CPU activity is not proof of successful routing. Do not run another build concurrently. Close the build window after completion, then run Collect-R98-Evidence.cmd. The collector saves a unique report-only ZIP to the Windows Desktop for manual review and upload (PS-TEST-01), even on a failed build. It excludes generated .fs/.bin and ROM/save files; no hardware operations or automated uploads. Run as the same Windows account as the build, never change ACLs just to collect.

Check the log, synthesis hierarchy, routing count, resources, timing and constraints before qualifying anything. Even a successful full build is review-required; no verified hardware recovery, gameplay, USB or timing qualification is claimed. No firmware package is supplied. Local tests exercise the option gate, source edit, failure receipt, and collector, not actual Gowin or Windows hardware.
