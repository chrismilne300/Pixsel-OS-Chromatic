# CHR-R15 independent host-only QA
Native emulator execution, not a Chromatic FPGA or physical Flashmaster test.

Reuses the pinned CHR-R14 SameBoy host library, source commit LIJI32/SameBoy@ea667ad79aa28409f034b1fd6da7304e1844750d, library SHA-256 dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879. All 49 Core source Git blob identities in the prior `research/chr-r14/diag/sameboy-source-blobs.txt` manifest were verified again, locally. Its source build instructions are in the prior CHR-R14 diagnostic README. Original minimal bootstrap (not retail boot ROM) and ctypes API from CHR-R12 A21 harness and CHR-R14 trace harness; CGB-E bootstrap initializes a synthetic grayscale palette and explicitly enters DMG compatibility mode. Neither retail boot nor FPGA bootstrap is represented.

Usage (Python 3, Pillow, existing qualified SameBoy shared library with exact hash):
```sh
python test_r15.py /path/to/libsameboy.so /path/to/Pixsel_OS_Chromatic_R15.gb
python audit_cfg.py /path/to/Pixsel_OS_Chromatic_R15.gb /path/to/r14_boot_helpers
```

For audit helper path: obtain existing `tools/chr_r07_kaico_static.py` and `tools/chr_r08_kaico_cfg.py` from this repository, plus `Opcodes.json` at git blob 6d5e4f309252ce6fa6b0716738ffdd5a1501747d from gbdev/gb-opcodes commit 376f61c86fdac2048f7ce5fe838ae756b306017e. No vendor binary required. The static graph test uses entry-rooted immediate store check, and lists unresolved dynamic and stack write sites rather than proving address bounds. The actual emulator trace covers CPU memory writes on executed paths.

The native PNG captures are directly from SameBoy's 160x144 pixel buffer; atlas frames are scaled 3x with nearest-neighbor. Labels live outside frames. No fabricated screenshots. Menu assertions cover five pages and return, held/released buttons, navigation wrap, opposite-direction cancellation and button-priority combinations, stable home/detail frame equality, and absence of CPU writes in 0000-7FFF, A000-BFFF, FF01, FF02 on exercised paths. This never validates the flashcart OS's own independent writes, ROM programming/cache flushes during selection, physical boot, SD media, Bluetooth, Wi-Fi or actual filesystem access.

No physical device path is accessed by the tools; user-provided firmware archive not used.

## Measured final outcome (27 Dec 2026)
ROM SHA-256 0d2b983efe6643e260c3fa916d2771ad1d17d71b27f22bda0607de8a9718d6ac.
- DMG-B: 76 assertions, 734 frames, 15,135 CPU writes. No cart or serial writes.
- CGB-E DMG compatibility mode: 76 assertions, 734 frames, 15,126 CPU writes. No cart or serial writes.
- Independent second run: emulator receipt byte-identical, all native PNGs, atlases, and bus trace JSON byte-identical.
- R08 CFG audit: 174 reachable instruction starts, no conflicting starts, no illegal/indirect-jump exits. 22 immediate store sites (all internal), two indirect store sites, eight stack write sites, initial SP DFF0. Immediate cart or serial stores: zero.
- Simultaneous-input fixture uses the SameBoy key mask with illegal/opposing inputs allowed and contact-bouncing emulation disabled for ideal simultaneous contact only. Ordinary single inputs test with bounce enabled. Initial harness run with default opposition filtering could not deliver both directions; initial attempt enabling opposition but allowing independent contact bounce split the intended simultaneous A+Down across polls. Corrected fixture, no ROM change.
- Both PNG atlases visually inspected: all six screens present, no accidental overlap or cropping, readable native Pocket Milo font. Dense single-tile title/footer spacing is intentional. CGB capture is of monochrome compatibility mode, not a claim of native CGB palette mode.

See `run.log`, `repeat.log`, `static.log`, `evidence/sameboy-receipt.json`, `evidence/static-cfg.json`, and both `evidence/*-bus-trace.json`. The ROM is an ordinary mapper-0 game, not GBOS. No actual backend actions in the menus.
