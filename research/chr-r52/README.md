# CHR-R52 — reuse open-source Chromatic cartridge-bus FPGA, guarded acquisition candidate

2026-12-29. Parent ebfb1df43baf4519c0ebd56e8474f5d277ead55b. Chris approved investigation of volatile FPGA loading, not persistent firmware updates or writes to the cartridge. No USB/JTAG/physical device opened; no firmware bitstream generated or loaded. R50 SD driver and Pixsel Link unchanged. Read the following as source qualification, not release.

## Better alternative to opaque Cart Clinic

Official Cart Clinic supports ModRetro-published games; proprietary image is retrieved by the updater and no exact owner copy or source is available for this study. Instead reuse [Fred Emmott's Chromatic FlashGBX FPGA fork](https://github.com/fredemmott/chromatic-flashgbx-fpga/tree/dced03649d4f5accd95847531180d1219d0ba937), based on public ModRetro RTL. Branch fe-v18.14 matches owner's reported FPGA version family, not an attestation of the installed bits. It adds a vendor USB bulk interface and direct cartridge pin control with no soldering. Companion [FlashGBX fork](https://github.com/fredemmott/FlashGBX/tree/69301f165da8ae86b2d3184e3e14761b71c2f364) has Windows support and an embedded openFPGALoader implementation. This is independent of Kaico hardware support; ordinary vendor application can perform cart writes; do not launch or auto-detect the Kaico with it.

Source pins (Git blob SHA1):
- FPGA top.v 3092211dcf0b5b713b261d0a7634f26cf8c0918b
- cartio/cartio_top.v dd7e725d21d7ad893959ae72f9c148c6f47e82c5
- cartio/cartio_types.sv c212b65a2cda1afffcfc3b32f36f62e1241dab13
- EMU/cartridge_interface.v 76d7d562608eb333ed4e0892582e80fe594835fd
- host LK_Chromatic/PAPI_fpga.cpp 2db5501d4d7e1c808481e32a9fd3941768224bc6
- host LK_Chromatic/openFPGAloader/gowin.cpp 91605b916fa9ec724899040de59c082cb5426f4d
- host hw_Chromatic.py 6aa17193ded95adcd6d8b9a84b34c2589535885a
- host res/fw_Chromatic.zip tree blob 250008c3b40d19fdd5bb17b53058b2dcfb789db7 (metadata only, ZIP not downloaded and bitstream not authenticated).

Three RTL file hashes independently matched locally. Other pins are connector-provided metadata. FPGA repo LICENSE is GPLv3. Patch generator only edits the pinned source from its original checkout; any distributed modified FPGA work must honor upstream license/source obligations.

## Volatile loading source audit

PAPI_fpga.cpp constructs Gowin with WR_SRAM (not WR_FLASH), external_flash false, and no MCU/user-flash input. gowin.cpp lines 95–98, 385–425 route MEM_MODE to SRAM erase/write; reset (268–272) uses reload/noop. GW5A detection sets external_flash true but only FLASH_MODE dispatches programExtFlash; selected SRAM route does not call either flash programming path. This is a source call-chain observation, not a physical proof that the tool never alters nonvolatile state or that recovery always works. GW5A checksum verification is skipped (219–227); eraseSRAM/writeSRAM returning false causes programSRAM to return void early, PAPI can report success anyway. hw_Chromatic.py 448–479 then waits for valid firmware identity (good secondary check, not a cryptographic bitstream readback); it does not examine the native return code at line 461. Neither failure recovery nor official recovery physically validated.

Exact owner version recovery metadata already in R38: official FPGA v18.14 a01aa375147943cbcd4a41f41585220d55e0c28a, artifact SHA256 3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde; MCU v4.6 63ed3b62b16768ad2415c9e3b865b438ca40fcc6. Preserve exact installed firmware; do not apply current updater or persistent flash to test this project. Recovery same version source/metadata not installed binary proof, still needs separate qualification.

## Important source hazard and proposed ROM-only diagnostic guard

Upstream cartio_top lowers WR/RD/CS and disables address drive simultaneously with the cartridge power request during disable/disconnect. cartridge_interface synchronizes enable before leaving RUNNING, so in a permitted cycle alignment the mux forwards low WR while power remains on. Data direction is read and address drive disabled; whether a connected Kaico would see a meaningful write is unknown. No actual damage or physical pulse measured. The problem matters because Kaico has mode-dependent flash/controller decode.

read_guard_patch.py generates a review-only change to the FPGA top-level cartridge mux:
- prevent normal emulator from owning cartridge bus even before the first USB packet and after disconnect;
- limit address enable, RD and clock forwarding to ready, enabled, ROM-space CartIO requests; mask data to zero outside that boundary;
- force core_wr and core_cs high, data direction read, reset/audio output-enable low for all CartIO and emulator requests;
- preserve the existing power/isolation FSM (including original pin levels while OFF, no rail changes);
- existing USB protocol retained for future fixed-map acquisition, not a new cart driver. SD aperture access deliberately blocked.

The guard uses a conservative ROM-only restriction, and cannot read a filesystem or issue SD controller commands. It is not a deployable design yet: combinational guard and clock-domain crossings (CartIO and hClk), address/strobe stability, actual pin voltage/shifter sequencing, reset/boot behaviour, CDC synthesis/timing, exact board revision, package build provenance and safe recovery all need qualification. No FPGA timing or electrical guarantee from Python checks. Even with WR high when powered in a digital model, transitions and physical pin behaviour require independent evidence. No hardware operations advised with this source.

## Genuine new local checks

Three exact Git blob hashes verified. Patch generator applied 16 unique anchors, refused changed source pin. 2,560 Boolean combinations of modeled state/legacy/pin controls, plus 65,536 address checks pass. Upstream shutdown counterexample model records three powered RUNNING samples before synchronized power-down; not a measured pulse length. No HDL simulation: Gowin, Icarus, Verilator and openFPGALoader are not installed in this workspace. No compilation, synthesis, timing closure, bitstream, transport, hardware or sector access.

Repeat from original upstream exact checkout:
    python read_guard_patch.py /path/to/esp32t/src/top.v > review.diff
Stage three original RTL files under basenames top.v, cartio_top.v, cartridge_interface.v:
    python test_guard.py /path/to/staged/files > receipt.json

## Next physical milestone

1. Qualify exact Gowin tool/license and build source (GPLv3), use RTL/CDC verification before any image. Verify fixed-map guard cannot produce a powered write strobe even through takeover, disconnect, power/reset and malformed packets. Do not run generic FlashGBX with Kaico.
2. Separately approve and verify volatile loading and exact original recovery with no cartridge inserted (no save, SD or cart risk). Confirm actual board and installed MCU/FPGA versions, capture exact image hash, explicit readback and fault handling, successful reversion to stock. User has authorized investigation only; no physical deployment.
3. Only after gates pass, acquire fixed ROM map twice and validate independent owner reference through R51 logic (the raw packet protocol differs; adapt capture verifier to FlashGBX pin protocol rather than pretending it uses Cart Clinic frames). Fixed map is not full NOR recovery.
4. For actual SD sectors, separately establish nonpersistent Kaico decode for R47 stock enable/read/stop sequence. Reuse recovered reader on raw cart transport only after gate passes; independent wire CRC or equivalent qualified integrity required. No broad unlock, no flash/save modifications or speculative writes.

This route gives controlled FPGA source rather than opaque diagnostic bitstream and leverages the user's Chromatic/USB. It is progress toward physical access, not proof that the existing Kaico driver works on hardware.
