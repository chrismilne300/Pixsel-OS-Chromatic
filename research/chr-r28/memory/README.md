# CHR-R28 memory/display qualification (emulator only)

No physical device writes or device access. Do not install internal test ROMs. No live SD listing or transport is proven.

## Exact reused inputs
* Official GBDK 4.4.0 linux64 release archive SHA256 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad.
* Pocket Milo SameBoy source revision ea667ad79aa28409f034b1fd6da7304e1844750d; shared library SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. Both tests used actual CGB-E native model 517 with synthetic boot.
* Original Pocket Milo UI07Z shelf.py SHA256 8c5ba298e90331cde1c04ace4f0004d320a9b9ceaa8990690b7ca3786539ca8a; assembler.py cc51e9c8b8bdc1d2216ff0552b011f8bd7e9b154f1216a97df5f550f6e175848.
* Original R19 catalogue_menu.c SHA256 a42a1ac5efe21dc72756af0aef55f2ada2bc50db7d430f18b6eac3b2dd99a0b7; prepare_assets.py 4a1f2f7bf33d583b04102bf9f93fcb08d727d8bda627c0f00ddce72873059b92; test_menu.py bd1f355f8f2e9f6dbc369433fe7de51f55ff67fb2711a87c517129486592d46c.
* R15 Milo font native JSON de982dbb0c654787ea9a3585942aba0e4b36642492a10bd207f9fd1a18c6e8bf; tile HEX 8c41acb2199e1384ad5ddd65334d2d4adba2825769a550531171ff3b3c8c02d9. Exact R17 catalogue/Petit FatFs and R27 native paired fixture provider with R26 synthetic FAT maker are reused as separate inputs.

Run build_memory_fixture.sh with paths to GBDK root, SameBoy Core headers and shared library, UI07Z. Run build_menu_fixture.sh with GBDK root, SameBoy shared library, R26 catalogue, prepared R17 native, R27 native, R19 menu, and R15 Milo paths. No public ROM output; only emulator replay.

## Standalone A/B
Only linker shadow OAM symbol changes: -Wl-g_shadow_OAM=0xc000 versus 0xc800, same C source and GBDK VBlank + sprite APIs. Native hardware OAM equals shadow all 160 bytes. C000 negative control: 159/256 reserved bytes, all 5 cursor C001–C005 and both fixture selector C020–C021 bytes corrupted. 69 actual C0 DMA events, native fault 1. C800: zero reserved, cursor, selector, 710-byte native static pressure or 2976-byte receipt mismatches; 1029 actual C8 DMA events, none C0. More DMA events from lengthy checks each logical update, not extra logical updates (both ran 64). Minimum SP DFE0 versus DFD8. Both guards intact, zero cart or serial CPU writes.

## Native catalogue integration
Existing R19 UI unmodified except renaming inherited main in wrapper. R28 seeds/reserves C000–C0FF, except two provider-owned selectors, guard C7FF and C8A0; calls R27 session with fixture case 1 MBR FAT32 and inherited menu. CGB native DATA C100–C58F (1168B), actual relocated shadow C800–C89F. 56 original navigation assertions in 1679 frames; root, details, nested directory, GBC 12-entry pagination, selection wrapping and return. Actual FF46 DMA events C8=1564 C0=0; reserved workspace unchanged, selectors 0100, all 160 hardware OAM bytes equal, raw 506 / pairs 253, sticky=0. Zero cart writes or serial writes. Synthetic FAT data, not live microSD. PNGs are actual emulator framebuffers.
