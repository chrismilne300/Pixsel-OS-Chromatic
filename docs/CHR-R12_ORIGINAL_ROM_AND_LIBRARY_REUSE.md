# CHR-R12 — original GB/GBC/SMS/NES test ROMs and library view reuse

27 December 2026. No physical device, serial port, radio, cartridge mapper,
console update, real SD or live save access. All tests local, synthetic or
actual host emulation. User wants Kaico flashcart detection and listing: this
checkpoint supplies ROM fixtures and reuses generic listing/type classification,
**not a Kaico protocol or detection claim**.

## ROM test data and evidence

Previously qualified original Pixsel EverBoy A21 GB/GBC diagnostic ROMs reused
exactly. Source package SHA256
bfac9fcf3637246d645f0ce220597e207e11adff10779b806ba255b9ae9a8043.
No user save, prefs/SD sidecars, EDAPP or firmware extracted. A21
build_fixture.py SHA256 1405607392d9a7e375ca1182b27fa8ace175e2fe3d376c2e0304a86030b032c1;
test_sameboy.py SHA256 15633c70b76ccfc3d1589422214de23401de78e67e8e6ea2c5e880a6e7b42703.
Fresh builds and older receipt hash compare match byte-identically.
No battery RAM/RTC or persistent saves in these test ROMs.

New original SMS/NES diagnostics are silent static geometric colour charts:
no copyrighted game text, character/art assets/music. Standard file-format
compatibility markers, no mapper beyond NROM-128 or SMS 32 KiB ROM.
Source reference [iNES](https://www.nesdev.org/wiki/INES),
[NROM](https://www.nesdev.org/wiki/NROM),
[SMS ROM header](https://www.smspower.org/Development/ROMHeader),
[SMS VDP registers](https://www.smspower.org/Development/VDPRegisters).
Both newly generated twice and byte-compared, and each genuine host emulator
run twice; captures identical. Host emulator is **not** the Magic Trick FPGA.

| ROM | SHA256 | Result |
|---|---|---|
| Pixsel_Preference_Test.gb (32768) | 5651bcd834dd057983515cbff29e2b54ac63ee0722cc3bc5bd2ff3a0202a334c | Fresh SameBoy test, 8 input indicators, original flash/tone pulse, 512Hz, no held-button repeat. |
| Pixsel_Preference_Test.gbc (32768) | 9625194e4cd042e9da23a8b396d0e3f740f0f37035536c92ca55b4f6f2b80dd1 | SameBoy CGB mode, same behavior, byte-identical idle captures vs A21. |
| CHR_R12_SMS_DIAG.sms (32768) | 04716c647235f9ef7af9c3325726a18d9e5583029b97fc6a2fe8ce9ad3f55742 | GPGX v1.7.4 120 frames actual 256x192; 660 tile-centre assertions, two stable frames. |
| CHR_R12_NES_DIAG.nes (24592) | 75a40bbf1a3c1ca76537920f22379f1532e0752a79e38622a84d1463f15d3ad8 | JSNES 1.2.1 120 frames actual 256x240; 840 tile-centre assertions, mapper 0, two stable frames. |

SMS capture raw RGB SHA256 2bdbfdc770468ac711ff2bd10d8aa5049b299b777ae472d80cd05d32715cf00b;
NES raw RGB SHA256 59692ee05e87ffbb660ea90a653a36f7d47145db11fc87b4ccb18be6b3519f5d.
SMS emulator reused existing Pixsel GPGX host binary v1.7.4 SHA256
055df3c147f5b0019f606228e75069cfbaad48eafc8a7bf70596236d7050de68
(not fresh source build, no Git revision established for this local binary).
SameBoy from Pocket Milo existing source qualification; exact library
8ecfbb14838cddfcc744093302036aa95fb76d7c3a28e6c516c6c6569afe3758;
uses original minimal boot, no retail boot ROM. Fresh harness used Python
3.12.16; NES uses Node v24.24.0. JSNES v1.2.1 pin
https://github.com/bfirsh/jsnes/tree/9a312c983be1bbb7dea5e6a6e1aafcdb9496e0cb
(Apache-2.0). All 12 upstream text source blob identities verified in
jsnes-pins.json, no third-party source binaries redistributed.

Deliverable: CHR-R12_Original_ROM_Transfer_Test_Pack.zip SHA256
7331fac6fffde3f79b7b2e275898b6871f72f22bf77ae025cd9dcb7b6de86430
(67622 bytes, 22 files verified by SHA manifest; no firmware, commercial ROMs
or saves). CHR-R12_Original_ROM_Emulator_Atlas.png SHA256
610d5c20634c8c317094db277cd924180c60dd6db9637a244846efca82ece3d5;
actual native captures enlarged 2x, labeled host not hardware.
Shiny Relay's established .gb/.gbc-only path selects the unchanged GB
diagnostic first; don't disguise SMS/NES as GB. Magic Trick supports
those formats on its qualified destination, not arbitrary flashcart.
No physical wireless transfer, FPGA core switch or SD access was attempted
under this workstream. A future approved test needs compatible firmware,
recovery, correct backend, and separately authorised write policy.

## Reused read-only library candidate listing test

No new filesystem parser or library UI. R06 strict FAT32 root parser
SHA256 739a9025a12b897c7646aec5e3c1696e43ec8cf09d763ace401689e0e039c806
and R02 sector verifier SHA256
ea4de4badaa48390fcdde8d0c12b0c7e4566dfaf8a29eb1e3bbdc862cd13459d.
Existing CHR-R11 recovered Petit FatFs and TXTReaderGB browser workflow
pins b473b93aa8e83988a23dc35e83aa2093d51cf00b (MIT) src/filebrowser.c
2335282c00cda6a42e17ceeb91fde33cf07054cb, pf_mount, pf_opendir,
pf_readdir APIs established by earlier host tests. Retain verified filesystem
checks and read bounds; no guessed mapper or physical command.

Magic Trick beta.17 exact commit 1d687d20de6303ba2d55ad99300f57967600ab0d
installer/library.py blob a8b73c226e589d0bc6b06cafad24b081ebe03839.
Fixture-only harness imports pinned R02/R06; AST-extracts and executes only
the exact upstream EXTENSIONS mapping and system_of function, no original
writer, target constructor, network, download or recursive disk walk.
Synthetic six-entry root has four ROM aliases with exact payload lengths,
one SAV and directory. For MBR and superfloppy, labels GB/GBC/SMS/NES and
lengths matched, 5 and 4 paired sector reads respectively, zero writes.
Type candidates **by filename only**, not content validity or launch permission.
Reject unknown/malformed media, retain distinct source identity and explicitly
gate real read transport, directory navigation, long-name, size, type and
launch validation. Never infer Kaico identity from title, current ROM,
legacy X7 driver or Magic Trick cart CFI.

Existing beta.38 native browser mcu/main/rom_browser.c
e78c5db02b1c86bf9fd4f68f5b3656b8342ace12 and
mcu/components/osd/system/rom_browser_ui.c 0023a7b26f140c0de87bee6c07e24065ccf19752
is appropriate presentation after separate verified provider. Its library
layout is internal CHROMAGIC/BACKUPS hierarchy, not generic Kaico card.

Reproduction:
python test_library_reuse.py PATH/chr_r06_fat32_model.py PATH/chr_r02_sector_model.py PATH/installer/library.py

All paths exact source checks; no physical backend implemented.
