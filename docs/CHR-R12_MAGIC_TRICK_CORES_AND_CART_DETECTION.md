# CHR-R12 — Magic Trick NES/SMS, boot detection and flashcart library reuse

27 December 2026. Source-only research and host fixture tests. No hardware action, ROM download, flashcart or Chromatic flashing, live data/save activity, or physical writes.

## Upstream pins and capability

- [Magic Trick beta.17](https://github.com/agentichunter-blip/magic-trick/releases/tag/v1.0.0-beta.17), commit 1d687d20de6303ba2d55ad99300f57967600ab0d, MCU beta.11; [beta.38](https://github.com/agentichunter-blip/magic-trick/tree/2935323deb5567f414a6008047a55f5802814423) commit 2935323deb5567f414a6008047a55f5802814423 (same main/tag when checked, 75 commits ahead), MCU beta.22. Release evolves five core slots and ten systems, including NES PAL and mappers 28/30. Do not combine release layouts/builds. Beta.17 author reports NES/SMS from internal SD and supported rewritable ModRetro cart, six systems, four core switches, battery saves, save states, Game Genie; author also reports temporary image freeze glitch and earlier intermittent NES restore freeze. These are upstream reports, not our measured hardware results.
- Beta.17 core IDs 50.1 GB, 50.2 GG/SMS, 50.3 Lynx, 50.4 NES. Core reload order GB → GG → NES → Lynx → GB, with NVS staged path and bounded hop counter. See `mcu/main/core_switch.h` blob abaff10ff7cab07d36d1ee6c7b21ecda64119c11 and `mcu/main/core_switch.c` 35206c50c65332f4030e94ca9553770414958bb1. Physical reload and NVS persistence are state changes.
- SMS core `fpga/cores/game-gear/emu_system_top.v` blob 1b7c914a00819b67b1af5ba0b11c2b501bc0a6f5, `fpga/cores/README.md` 7dfa3ae3fa34cf430cb337cef9f1c82c835fec72: SMS mode selected with gg=0, ggres=0 and path type, Start acts as Pause NMI, 256×192 to 160×120 or stretch. Core utilises 56/56 BSRAM. NES `fpga/cores/nes/core/board/nes_video_bridge.sv` eeb41d2924ca5e8f73f577a5ded4326916981ec5 scales cropped 224 scanlines to 140, no full-frame buffer. `fpga/cores/nes/core/rtl/nes_board_core.sv` f12294c67e7bf6d543195b9709cae1db9a7c2f6f handles timing/PRG/CHR. Upstream NES simulation reports include 17/17 CPU instruction tests, 11/11 sprite hit, 8/8 APU, 4/5 sprite overflow and partial MMC3/MMC1 test results, **not full compatibility**; not rerun locally (GHDL/Verilator/Gowin unavailable). Hardware qualification still required.
- License gate: NES MiSTer GPLv3 cf7fe6c394b9568896b903c62b38aa4ee58491f2. SMS MiSTer 66f16d5c656fd8906d62570da4d258875bcee684 explicitly lacks license in both tagged CREDITS. Do not copy/imply blanket GPL clearance from parent repository. Link and investigate only until license established.
- Beta.17 Wi-Fi operates on supported stock-format storage, not arbitrary physical flashcart microSD. NES Wi-Fi file service not supported with NES core active; return to GB/GG. Only supported ModRetro flash carts are documented; these are AMD-flash MBC5, not Kaico/X7 SD. Multi-core GB shell removes UVC streaming, keeps CDC. This conflicts with preserving stock feature unless regression recovered. Do not install as an interim test.

Recovery documentation at beta.17 `docs/recovery.md` e19763d2f8ccbf3f45be97af9abdfc54e691427a; installer `installer/core.py` a8f386a5527cf2ce99545994a8d3902ae7de14ef. Claims full private MCU backup (contains Wi-Fi credentials), stock layout check, matched MCU/FPGA/partition install with partition table last; multiboot updater incompatibility necessitates Magic Trick uninstall/backup restoration before older tools. No install, backup, or restoration attempted. Require independently confirmed backup, compatible recovery and rollback sign-off before any custom firmware.

## Actual offline test results (exact beta.17)

GCC 14.2, Python 3.12.16. Text blobs verified by git hash-object from exact pin, no binary assets fetched or device accessible. Host test executable is temporary.

- `mcu/tests/host/nes_rom_test.c` f386f90ed9ec77deb3ec1c13dbf21bbff9c182ab and `mcu/main/nes_rom.h` 522e1787a5fb9cc876faddd3f39c2a3bdf8258fd: PASS normal, PASS ASan/UBSan with leak detector disabled (initial leak detector cannot run under executor). Synthetic iNES/NES2 headers, mapper 0/4/69, trainer offsets, RAM metadata, invalid/truncated header and unsupported mapper 5.
- `mcu/tests/host/core_switch_test.c` 5a5b5a67802fb8aada0bfb007a67b700d36ab9bc: PASS durable handoff, reset consume, bounded retries and NVS/UART failures with mock implementations. No real NVS or reconfiguration.
- `installer/tests/test_cartridge.py` 3317dd4802affba9f6ddf80cd8f8e0452391d0fc, `installer/cartridge.py` 1b72b0dfd1afa2057115a7bfc7374c13cea5fa5d, `installer/library.py` a8b73c226e589d0bc6b06cafad24b081ebe03839: 13 PASS after explicitly excluding three tests requiring dedicated-cart graphical/font binary assets. Previously attempted 14 tests yielded 13 pass and one missing font asset error. Network socket creation and real target constructors refused during selected rerun, serial imports refused. Wi-Fi/cart/save writes refer only to test bytearrays; lossy USB fixture fake serial retransmits corruption. Synthetic data only. Tests check .nes/.sms classification and cart layout parse, changed-cart rejection before mocked write, mocked Wi-Fi round-trip, clean and damaged serial recovery. No physical result.

Receipts: [host](../evidence/beta17-host-tests.txt), [sanitizer rerun](../evidence/beta17-nes-sanitizer.txt), [cartridge fixtures](../evidence/beta17-cartridge-tests.txt).

## Automatic cartridge detection — reuse the real boot gate, do not generalise its identity

Exact beta.38 current source (link paths at [pin](https://github.com/agentichunter-blip/magic-trick/tree/2935323deb5567f414a6008047a55f5802814423)):

| Path and blob | Reusable element | Gate |
|---|---|---|
| mcu/main/boot_resume.c 6c5cd256e93bb025a68f5a83ad9f5b3e627a4437 | CartridgePresent, CheckPhysicalHeader (62–160), BootResume_Run (383 onward). Bounded Ping, maintenance busy rejection, fixed-bank block 0 read, double identical uniform F0/FF/00 open-bus check, always releases session on failure, physical cart takes priority. | Enter maintenance holds GB core reset; no cart mapper/RAM/flash writes per source. Read-only cart semantics do not imply no console state changes. A title match `MAGIC TRICK` is only that upstream format's weak shortcut, not Kaico identity. |
| mcu/main/cart_link.h 296a517b7bf7a970ba351f097389f1ced70da3e9, cart_link.c 01a6bce6563aced5302b4876fee2f5fa5377dcb3, cart_bulk.c 9ad62fff1d2fcb836ef5d044f348edfcc2fb6795 | Existing framing, arbitration and `CartBulk_ReadBlock(0)`. | No active serial commands with stock firmware or running game. `CartBulk_ReadCart` at 1011 performs mapper writes before reading banked windows. Do NOT substitute it for fixed-bank read, even for reading SD. |
| mcu/main/cart_store.c 4a2ce8dd0d1ae3179460904f713e804b5739393f and .h 48f74b19104204f42b44bde801e0bacc0b7e9635 | CRC-checked directory entries, VFS read-only frontend, own-game entry, menu API and staging. | Format proprietary to Magic Trick cart layout; refresh writes NVS cache; boot synchronisation can export live saves and art; identify/CFI sequences physically write to memory-mapped bus. Not safe/appropriate for generic Kaico or X7 probe. |
| mcu/main/rom_browser.c e78c5db02b1c86bf9fd4f68f5b3656b8342ace12, mcu/components/osd/system/rom_browser_ui.c 0023a7b26f140c0de87bee6c07e24065ccf19752 | Existing ROM directory/menu/preview architecture, separate own cart and virtual game entries. | Reuse UI path after verified provider; do not union cached cart entries with a replacement cart. UI presence is not SD protocol. |
| mcu/tests/host/boot_resume_test.c 656b6b4eb586d9775d660c0313cb07fa67070108 | Upstream mocks assert cart operations, failures, unstable header, no unwanted boot and cartridge priority. | Source reviewed; not full suite rerun (CMake links LVGL host and large intro assets). |

An external flashcart is not identifiable solely by GB MBC type, Nintendo logo, ROM title, board labels, empty-bus response, active loaded ROM, or Kaico's visible OS menu. A loaded game may make Kaico indistinguishable from an ordinary cart on fixed-bank reads. No known owner-matched immutable signature and no proven Kaico SD protocol from R06–R11. Never use CFI/JEDEC probing or X7 register sequences for classification.

## Proposed Pixsel diagnostic (write-disabled / not hardware approved)

1. Start on original GB/GBC core with no game active and no USB transfers, no save in progress, no new firmware installed merely for discovery. Confirm known stock recovery route first. Keep ordinary cart boot by default.
2. Once a later explicitly authorized and reviewed **Chromatic-side** diagnostic build exists, read the fixed-bank 0 header twice via the existing bounded maintenance mechanism; require stable presence, both successful reads, matching hash/checksum, valid cleanup. Compare ordinary cart, empty slot, Kaico boot/menu states and repeated power cycles; store only non-identifying header metadata and private digests, not ROM payloads. Any reset/hold/write risk or unexplained reply stops; no auto-boot or user-visible change as part of the probe.
3. Classify EMPTY, PRESENT_UNKNOWN, or candidate profile only; unqualified signatures stay unknown. Do not enable a filesystem on a title match. Repeated matching observations on one cart do not establish model identity. Flashed OS byte hash is not immutable hardware ID. Verify independent profile-specific identity signals before driver enable.
4. Separate read-only provider contract `list()/stat()/read()` from transport. Existing R11 Petit FatFs parser and R11/R12 X7 host fixtures already qualify generic listing and fragmented file reading; use them, not new FAT implementation. A Kaico-specific disk adapter is gated on exact owner OS/hardware and proven SD command semantics. Mapper initialization/control writes are still physical writes, and cannot occur in current scope.
5. Then reuse menu browser to present source-labeled libraries (physical cart own game, internal SD, Kaico SD and X7 SD independently). Bind cache to verified card/media identity and invalidate on swap, power cycle or any error. Launch legacy GB/GBC normally; for SMS/NES, a valid selected ROM must reach the correct supported core's SD/virtual-cart staging path before core switch. Neither SNES nor unsupported mappers are implied. Require spare disposable media, homebrew fixtures, checksums, and separate explicit stage approval before any physical writes.

**No physical device operations authorized or performed.** Kaico vendor recovery remains separately necessary if its own firmware is ever altered; this proposal does not alter it.

### Additional measured detection evidence (beta.38)

The original Pixsel host fixture in `tools/chr_r12_boot_probe_fixture.py` and `.c` first verifies exact `boot_resume.c` Git blob SHA and extracts four relevant functions into a temporary compiler input. It uses no real transport implementation. **16/16 scenarios PASS** (GCC 14.2) for the pinned upstream functions: stable uniform open bus, changed empty header, anomalous/nonuniform responses, ordinary cart, title spoof (magic label wrongly accepts arbitrary matching header), read/enter/exit timeout cleanup attempts, bounded five ping attempts, maintenance busy and absent flag. Only fake Ping/Enter/Exit and fixed-bank block-0 read are permitted. Successful simulated cleanup does not certify an actual timeout's cleanup or prevent reset on a physical console. Whole upstream LVGL-linked boot test not executed.

Receipt [beta38 boot probe](../evidence/beta38-boot-probe-fixtures.txt). Reproduce with local exact pinned source (no device, fresh temporary executable):

```bash
python3 tools/chr_r12_boot_probe_fixture.py /path/to/magic-trick-beta38-checkout
```

The complete beta.17 reproduction runner verifies all 19 input Git blobs before compiling the two existing C tests and running the 13 selected Python fixtures. Final combined [receipt](../evidence/beta17-host-probe-combined.txt) records all Git blob identities and passes:

```bash
python3 tools/chr_r12_magic_trick_beta17_probe.py /path/to/magic-trick-beta17-checkout
```

No third-party code is bundled in the Pixsel fixture tools; obtain the exact source revisions independently. 

### ChroMagic's existing single-core diagnostic and menu

[cursedtoast2/ChroMagic exact main](https://github.com/cursedtoast2/ChroMagic/tree/e611a1ef36eb9aa93f706d836f5b0e46129d7137) e611a1ef36eb9aa93f706d836f5b0e46129d7137 is another direct reuse source. `mcu/main/cart_bulk.c` cdf8e98414032d0091db5d7930d198891f7a6bf5 lines 864–915 already implements ConsoleProbe: Ping, Enter, ReadBlock(0), Exit, prints the cartridge's 0x100–0x14f header. It exits only on acknowledged Enter; timeout may leave uncertain maintenance state, and does not recheck stable header, so prefer later Magic Trick's cleanup/retry pattern. No execution of either console command on hardware. Do not output raw cart header bytes in Pixsel logs. `mcu/main/cart_backup.c` 3ce86a4db75b7fa75dc41d55e300b5bd27161bc4 explicitly normalizes mapper via writes before reading a header (lines 150–255), excluded from diagnostic. `mcu/main/cart_mapper.c` e1cd337ca79dd59bae5aac11d34bfca9c163dc0c interprets header mapper/size, not SD controller identity. `mcu/main/rom_browser.c` ebdd4c76c306261f011de024bed2a2e8e2caf276 browses /sdcard/CHROMAGIC/BACKUPS (console storage), while existing `mcu/tests/host/rom_browser_test.c` 7695aa423471b4bc0f37c85e5e6f31b95dcffe1f exercises a mock mount, nested directories, filters and launch selection (review only). Reuse menu/list architecture but keep separate provider for actual physical flashcart SD.
