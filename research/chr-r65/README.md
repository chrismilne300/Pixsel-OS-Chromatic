# CHR-R65 — stock report review and isolated fork compilation

31 December 2026. R04B owner-generated PnR, timing, pin and power reports
match previous build and pinned target, confirm Gowin 1.9.12.04 (64-bit).
Actual report analysis: 42,618 paths, 27,682 endpoints; zero reported setup
and hold violations; 22 clock/type TNS rows zero. Worst reported setup
+0.993 ns; hold +0.130 ns; recovery +0.892 ns; removal +0.050 ns; pulse
width +1.965 ns. Eight Fmax rows exceed associated constraints. Positive
timing is restricted to analyzed paths and stated models; not universal
CDC proof. Seven clock-relation warnings and existing cartridge read
multicycle assumptions remain, as do other baseline warning review.
All 125 report locations and all 223 explicitly constrained attributes
match exact stock CST. This is logical constraint agreement, not independent
PCB or electrical proof. Primary and LW clocks both 8/8, CLS 10131/11520,
BSRAM 44/56; resource pressure requires scrutiny in later fork build.
Power analysis 182.665 mW estimate, not measured. R04B artifact hashes
owner-reported only, not independently read back. USB03-08 remain locked.

R05 runs exact public FlashGBX fork dced03649d4f5accd95847531180d1219d0ba937
and pinned MiSTer 44f43d5797cf6e67480c156b47974d6f1ca9ce4a; 87 enabled
project inputs plus five metadata pins (92 total). Stock and fork share
exact build.tcl, build_options.tcl, process config, physical and timing
constraints. Same narrow reporting-option delta as successful R04B.
R05 does not modify fork HDL or add any device I/O commands. The source
already contains cartridge access logic, which is NOT SAFE TO DEPLOY.
Owner compiler hash remains pinned. Outputs held for review; no hardware.

The pinned fixture files previously used for R04B CI are reused (same
exact stock/fork build-options and config blobs). R05 PowerShell offline
self-tests run only; actual fork synthesis pending owner run.
