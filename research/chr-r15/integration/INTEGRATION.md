# CHR-R15A integration — ordinary Game Boy UI test

Build with Python 3 (no external dependencies or assembler required):
From the repository's research/chr-r15/integration directory, recover the exact existing dependencies first (local checkout containing R12 commit):
```sh
git show 5a0c72477563be1bc36e3b2760f0003023e5c397:research/chr-r12/romtest/source_a21/build_fixture.py > a21_build_fixture.py
cp ../milo/milo_tiles_A0_FF.hex ../milo/milo_font_native.json .
python build_pixsel_os.py
```
Output: `Pixsel_OS_Chromatic_R15.gb` (rename to `PXR15A.gb` for short flashcart-friendly filename; identical bytes, ordinary ROM only). 
SHA-256: `0d2b983efe6643e260c3fa916d2771ad1d17d71b27f22bda0607de8a9718d6ac`. ROM-only mapper $00, 32KiB ROM, no cartridge RAM, no CGB flag, valid header/global checksums.

## Exact reuse
* A21 builder `a21_build_fixture.py`, source prior CHR-R12 commit `5a0c72477563be1bc36e3b2760f0003023e5c397` (original `research/chr-r12/romtest/source_a21/build_fixture.py`), SHA-256 `1405607392d9a7e375ca1182b27fa8ace175e2fe3d376c2e0304a86030b032c1`. Reuses byte assembler/linker, GB cartridge header compatibility marker, same startup DI/SP/IE/IF and safe LCD-off checks, same stable VBlank waiting, nibble-select input polling with six settling reads, and bounded copy loop. Does NOT reuse A21 pulse or APU tone code; UI test silent. 
* Pocket Milo UI07Y source archive SHA-256 `951a8684e5070cdf6a53d877436c79cc82ae94f3827d1e136e8327d104c31975`; exact native font+UI asset tiles A0–FF (96 tiles, 1536 B) SHA-256 `4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c`. Recovered and independently verified by Milo recovery agent. No Milo game code/mapper/save/serial/IR/boot transplanted. Original tile shapes, actual native frame and cursor retained; grayscale inversion for normal (XOR FF both planes), native pixel data retained as inverse. `milo_tiles_A0_FF.hex` is exact byte reproducible text representation. `milo_font_native.json` is exact recovered character mapping. 
* New UI feature: independent menu row tables, page layouts, volatile button edges, wrap-around control, current-selection preservation and status labels.

## Actual runtime contract
C000 previous combined input (directions low nibble, actions high nibble), C001 selection 0–4, C002 page 0/1. Up/Down wrap on menu, A opens one of 5 passive pages, B on details returns to same selection. All other individual inputs inert. Press-and-hold triggers once, opposing Up/Down cancel. A priority on main, B priority on details. Ordinary row navigation redraws 40 tile-map bytes during VBlank. Page transitions stop LCD safely in VBlank, redraw fixed 576-byte visible map, re-enable; no per-frame LCD disable. No automatic repeat. Fonts and native frame are monochrome due to standard GB header.

## Scope boundaries
All visible labels are UI prototype status, not detection results. Game list, SD driver, Wi-Fi/Bluetooth, photo ingest, live system settings are not implemented. Code intentionally has no cart bus commands, no serial writes and no persistent save handling. Normal flashcart boot/ROM programming can have cart-side effects independent of the ROM's CPU writes. No hardware run, GBOS replacement or firmware update done or required. Do not rename this as GBOS.GB. 
