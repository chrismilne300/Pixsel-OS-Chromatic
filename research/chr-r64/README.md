# CHR-R64 — Windows stock synthesis admission

31 December 2026. Recovered CHR-R63 from development branch dev/chr-r32,
commit 4e02aa37317998df89db0a118c8a6580b0bed74d. R63 Windows CI receipt
confirmed 63 synthetic tests. Owner reported successfully entering
Gowin 1.9.12.04 Tcl 8.6.4; set_device and run exist. This is command
availability, NOT proof of licence activation or a successful synthesis.

## R04
- Five retained R03 PowerShell files are copied byte-for-byte from the
  owner-visible R03 archive. New Scan-R04 and separate Start-Build-R04
  route are compile-only; R03 menus remain available.
- Source manifest: canonical ModRetro stock a01aa375147943cbcd4a41f41585220d55e0c28a
  (84 enabled inputs plus five project metadata files), reference fork
  dced03649d4f5accd95847531180d1219d0ba937 (87 enabled inputs plus five),
  same MiSTer submodule 44f43d5797cf6e67480c156b47974d6f1ca9ce4a.
  The source SHA-1 and byte lengths derive from the upstream Git tree
  responses; four project files per target were independently hashed.
- Actual Tcl 8.6 mock used each exact maintained build.tcl,
  build_options.tcl, IDE project and process config. Stock: 84 add_file,
  54 options, 1 run all; fork: 87, 54, 1. This is NOT synthesis.
- Windows offline self-test workflow parses R04 scripts and invokes
  synthetic pin tests only. No compiler or hardware on CI. At publication
  this new workflow has not yet been observed to complete.
- Build on owner's Windows PC: exact owner-reported compiler path,
  disconnected typed consent, fresh clone, detached commits and clean
  worktrees, raw Git blob verification of 89 stock inputs, maintained
  build.tcl, output hashes and local raw logs. Status is never hardware
  qualification. The shared JSON omits local path, licence and raw logs.
- No FPGA or SD calls, no programming/loader integration, no local compiler,
  no actual compiled bitstream. R04 stock build and Windows self-test
  execution still pending. R63 physical USB01/USB02 remain accepted;
  USB03-08 remain blocked.

## Next gate
Review owner stock synthesis/P&R output, compiler metadata, warning and
error counts, pin report, timing and exact artifact hashes. Then admit
an isolated build of the pinned fork as compile-only reference and
develop the identity-only diagnostic separately, with cartridge power
disabled and qualified CDC/ownership/shutdown. Never deploy either
unmodified stock or FlashGBX reference output from R04. No Kaico or
internal microSD hardware access until separate stages qualified.
