# CHR-R19 native catalogue browser (28 December 2026)

Fixture/UI qualification, **not live Kaico access.** Actual Game Boy browser uses unchanged R17 FAT32 one-directory catalogue and R15/Pocket Milo recovered art. Two separate builds: PXR19F contains synthetic ROM-resident FAT32 metadata (no physical SD), and PXR19B links exact CHR-R19 blocked provider at commit e271b0216e26ddd08d21cdc8d50626219a548cce, returns NOT READY, and never falls back to fixture data. Neither is a GBOS replacement or a requested hardware test.

## Implementation

- Native C, GBDK 4.4.0. Root plus R17-accepted nested 8.3 paths to depth four, six entries per page, Up/Down selection with wrap, Left/Right paging, A enter directory/show ROM metadata, B parent/back and Start retry/reset. Parent page/selection preserved. Full map redraw on actual input edges. No game launch, payload reads or saves. Error or not-ready clears entries; explicitly blocked UI, not empty-volume claim.
- Unchanged R17 parser, fixture generator and PFF. Fixture reads sparse R17 synthetic FAT32 MBR sector metadata, not hardcoded list. 512 partial-sector requests max, immutable metadata locations, bounded ranges, sticky errors. No file payload sectors.
- Exact 96 Pocket Milo tiles, original and inverse (192). Added 28 original normal/inverse punctuation tiles: every R17-allowed short-name punctuation visibly supported, including the tilde in LONGNA~1.GBC. Generator asserts complete supported input alphabet and unique punctuation bitmaps. No substitution of legitimate SFN characters and no modification of native tiles. Raw asset SHA256 4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c.
- Volatile test-observer receipt D000:D04B. Linked DATA C0A0:C325 (fixture) or C0A0:C324 (blocked), not a proven worst-case stack bound. No cart or serial CPU writes observed. No filesystem write/file-payload symbols linked.

## Reproduce

Stage R16 dependencies in research/chr-r16/fs according to its README: two exact original host diagnostics and pinned upstream PFF text. GBDK release archive SHA256 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad. SameBoy source commit ea667ad79aa28409f034b1fd6da7304e1844750d (v1.0.5), codeload archive SHA256 919125922211e630f244b979010ba394fee2b23b80147aa98c38c23c8496d365. Actual rebuilt shared library SHA256 0f27d42e5294022736b95fd3818f70bbac314245fe008e5fa879f866739785b6 with make -j4 lib. Missing cppp warnings generating unused public headers; compiled shared library directly exercised. R17 minimal original boot fixture reused; no retail boot ROM. Pillow required for screenshot harness.

Run bash build_menu.sh /path/to/gbdk /path/to/libsameboy.so from this directory, then python make_atlas.py if desired. Build emits inherited PFF disabled-write/unreachable-code warnings. Both 32 KiB mapper 0, no SRAM, valid header/global checksums.

## Results

| ROM | DMG | CGB compatibility | Cart / serial CPU writes |
| --- | --- | --- | --- |
| PXR19F | 56 assertions, 543 frames PASS | 56 assertions, 547 frames PASS | 0 / 0 |
| PXR19B | 16 assertions, 56 frames PASS | 16 assertions, 56 frames PASS | 0 / 0 |

Root, nested directory, file metadata, page boundary, page return, cursor wrap, parent selection restore, Start reset, blocked retry exercised. Actual screenshots captured from both emulated models, final 3× CGB atlas assembled from captures. Test receipt includes screenshots hashes, expected interactive states and CPU write counts. No actual Kaico transport, firmware deployment, physical write or hardware test.

SHA256 PXR19F eb46dd19d596bffd351354c04cf71e0a556a0c2dc75a0cf11769e044a75bbd93; PXR19B 752176c8a3dcfaab57d85404cef9adb7692cac0cbb72ddf432bca74d6d23b317. Map SHA256 PXR19F f1af8a413724927712896a995471e98e1a6bee84ee89d5fd3d7894787450c69a; PXR19B 1cfaa6fc077205758154f949055c3dc2165cd9da35668913b5e2830aeed0c732. Receipt b82f1e0f163148f6cd9029e5873f17fcedcbe17889f42564bf0f261203394f2c.
