# CHR-R63 — build preflight (no FPGA load)

## Reuse and recovery

R60 recovered the maintained FlashGBX Chromatic source plan. Use the canonical upstream repositories, not a bundled third-party checkout:

- Stock reference: https://github.com/ModRetro/oss-chromatic-console-fpga at a01aa375147943cbcd4a41f41585220d55e0c28a (README re-fetched in R63; states that Gowin FPGA Designer 1.9.12.03 was validated and other versions were not validated for current streaming changes).
- FlashGBX fork: https://github.com/fredemmott/chromatic-flashgbx-fpga at dced03649d4f5accd95847531180d1219d0ba937. Its esp32t/src/Gameboy_MiSTer Git submodule is 44f43d5797cf6e67480c156b47974d6f1ca9ce4a, configured to https://github.com/MiSTer-devel/Gameboy_MiSTer.git (.gitmodules blob 61559410c7fab54d0feb30f774065ac959f12dc6, re-fetched R63).
- For offline recovery in a clean scratch checkout, clone the fork, checkout the exact commit detached, initialize the pinned submodule (do not use a remote submodule update), verify both HEADs and clean status. Use the upstream licences. Do not use release binaries as a substitute for an audited build.
- Exact target GW5A-EV25UG256CC1/I0 revision A; project device GW5A-25A; top module top. R60 project Tcl source pins and retained Git inventory hashes are specified in audit_manifest.py. CST 5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c; SDC 66a8415cb6226958e4d9f22a5294b1090c0f7972.

## Offline checks

Run `python r63_fpga/audit_manifest.py r60_fpga` using the existing local R60 evidence folder (four pinned source metadata files under esp32t, upstream.json and submodule.json retained inventory, mock_gowin.log). Run `python r63_fpga/test_manifest.py` for the negative fixtures. The audit can additionally accept an exact full fork checkout path as the second argument to verify both commits, clean status, four project inputs, and every enabled source blob. That optional full-checkout mode was **not executed** in R63 because a full checkout is not present.

R63 repeated the R60 Tcl mock (`tclsh r60_fpga/mock_gowin.tcl`) byte-identically, verified exact local inventory SHA256 hashes plus all four project input Git blob hashes, and checked 87 ordered source entries (61 Verilog,23 VHDL,1 CST,1 SDC,1 other), 8 submodule files, 54 unique options, 1 run all; no missing manifest references. A changed inventory blob SHA with identical paths is rejected. The retained JSON inventories lack the root tree object's SHA; the byte pins verify the retained snapshots, not an independent reconstruction of Git's tree object. Optional full checkout verification binds the source blobs to actual pinned commit identities. Nine offline fixtures passed (one positive, eight negative); see manifest_tests.txt and manifest_receipt.json. No compiler, bitstream, USB, or SD access. No source package, proprietary tool, or licence distributed here.

## Build gate (not yet qualified)

1. Owner installed Gowin EDA 1.9.12.04. Licence validation failed, so compile readiness remains unproven. Do not collect/share licence file, keys, usernames, machine identifiers, or floating server settings. Wait for owner confirmation EDA starts after local licence activation; independently inventory compiler version/hash (Programmer version is not compiler evidence).
2. Physically disconnect Chromatic before compile-only tasks. Verify the actual full source checkout, exact package, all constraints, generated IP, source-language modes and all build options. Retain tool version/hash and complete logs. 1.9.12.04 is a new candidate compiler version versus R60's 1.9.12.03 reference and requires qualification.
3. Only once ready, use maintained CLI command `gw_sh build.tcl` from the pinned checkout's esp32t directory, locating the actual installed compiler first. Do not invoke duplicate wrappers or any Programmer/loader command. Compile stock reference baseline and separate audited diagnostic design; retain synthesis/P&R logs, pin map, timing reports and exact output hash. Treat error/warning, missing constraint, unknown IP, wrong part, unrouted/timing-failing design or unknown image as blocked. Exit 0 is not permission to deploy.
4. Existing R52 design held /WR and /CS inactive but cannot access SD. Known physical risks: PHY_CLKOUT (~60 MHz) vs hClk (~16.78 MHz) asynchronous CDC, combinational shutdown guard and raw bus sampling. Require qualified handshake/ownership CDC, safe reset/reconfiguration/timeout/disconnect and shutdown sequencing, /WR and /CS inactive through shutdown, correct power, direction and no accidental cart bus drive. Freeze emulator, keep cartridge_enable off during initial empty-slot PING/FW_INFO test; require unique diagnostic identifier. Upstream security settings do not prove rollback.

## Hardware stages (all locked)

- USB03: approved candidate SRAM-only volatile image, empty slot and identity-only protocol after verified design, exact image provenance and approved rollback plan. Require explicit new owner consent; no persistent update.
- USB04: qualified ROM-only Kaico acquisition and known repeatable reference. No generic FlashGBX auto-detect or SD mode writes.
- USB05: exact physical volatile selector decode, narrow allowed controller read setup, bounded ready/cleanup, complete 512 bytes and CRC, compare repeat reads to independent same-card LBA0. R47/R49/R50 modeled path not sufficient to approve physical access.
- USB06: validated FAT32 geometry, directory and cluster traversal; compare owner card host listing (not synthetic/cached) without writes.
- USB07: bounded, owner-selected ROM extraction with exact same-card SHA256 comparison.
- USB08: separately authorized and qualified disposable-media transfer with verified destination/write semantics, integrity, recovery; no permanent firmware updates.

Each stage remains fail-closed unless evidence is complete and explicit consent exists. After physical actions require stock restoration and owner-confirmed normal boot; no retry on error. The existing R02 success does not authorize new device operations. Until a stage is actually run, report firmware_loaded=false, cart_commands=false, sd_sectors_read=0 for offline diagnostics.
