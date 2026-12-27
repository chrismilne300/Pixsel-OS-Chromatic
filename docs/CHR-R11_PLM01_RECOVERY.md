# CHR-R11 — existing Pixsel Link picture work recovered

27 December 2026. User-confirmed target Pixel 7 to Chromatic over Bluetooth. Recovered codec is not a Bluetooth receiver or hardware/display test. Retain for Game Boy Camera/PL14IR/Lab17 grayscale interchange; prefer existing Android RGB565 protocol for first colour display.

- [Pixsel Link PLM01 exact commit](https://github.com/chrismilne300/Pixsel-Link/commit/8a3aef35388df208474c5525d9e921991970c5ba), STATUS.md blob a18d8d2aad4fe660cfb02ab6c996168eb7cd4676 and README.md 94e4522c7d65ae845101f628ace4f80fded4f745. Recovered existing user-owned pl_photo.c 38dfa400c46ccea49a24ed07b4b5e3eb2b4bb412, pl_photo.h eaef5a141136d73cbee318bec4f150d241f49b05, test_photo.py 499bd99b4d0dd1cfc127317aa37cfd0f6d8e1fc8.
- Lossless conversion between 128x112 2bpp Camera-style tile-planar and 3584-byte packed row-major grayscale, white=0 black=3, disjoint buffers; no resampling, transport, metadata or display. Fresh local/hosted tests 104 deterministic patterns, 1,490,944 pixel indices, exact round trips and length/capacity/identical-buffer/null guards PASS. Two previous archived PL14IR fixtures not rerun. Hosted ce302cdcabf3d595d3f822ff9c93f3c56a9f4aa7 [run 52150206182](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52150206182), job 161259126999. Three exact blobs matched.
- Lab17 archived stream and PL14IR traces previously rechecked, not hardware transfer. Lab23 c313b8f6292d1e4c66eb1b5669a1db74e14ef4f4 and PLM01 scheduler/Java bridge qualify outbound long text, bounded ACK/explicit approval in host tests, not inbound phone photos or radio; 500 UTF-8 byte ceiling not image transfer. Lab18N 160356304831a9fb02246b905ebb27b399f21332 separates scan, secure echo, joint neutral HID; external echo/BlueRetro recognition unqualified. Retain without HID picture tunneling.

## Pocket Milo and EverBoy

My-Little-Pocket-Milo recovery branch [0c78b0c8be67340e0de925bc92e5296ddaf0b4e3](https://github.com/chrismilne300/My-Little-Pocket-Milo/commit/0c78b0c8be67340e0de925bc92e5296ddaf0b4e3), README b68ebdd9c6e668e3a2f5e6b8cda7215f64dbb0e8, UI07K README cfaded9b03ad33e2d9da6a0492292ff9ea6b414b, UI07L README b3f8db017aabcf0e49a189247301c5ded2797a18, HARDWARE_ACCEPTANCE.md 26bd485f65f823ced56b61eed371b866366bf009. Existing actual SameBoy results: native CGB Camera PRINT-receive (5 wired scenarios), paired wireless album transfers, Save/Discard and palette/CRC preservation of edited 5760-byte 160x144 payload (UI07L). Inherited resend transition artifact; physical Camera/link/IR/printing unqualified. No fresh emulator run, ROMs or personal saves copied; retain established album/camera flow and format, not Pixel BLE code. Distinguish 160x144 album from PL14IR 128x112 codec; never silently change dimensions or save schema.

EverBoy EB-A03 README 54a7dd09bbce4f43bb1ceee0c432ef22d89afad6 records offline FPGA/bus and its own native DAC physical proof; not Chromatic BLE/display. Keep for future EverBoy connectivity.

## Test card

Original 32x32 RGB PNG, 16 uniform 8x8 cells; user can save the separate file on Pixel. PNG SHA256 fe7a870a94d480ffcf69112bb3abc0da64c70555600daa961ad5f4c7ef4205c6, RGB888 SHA256 84968dc633fee1d1723d37a6fec805f2e648cbf0c023aa739e29677e940cb0b5. Colors row major: ff0000 00ff00 0000ff ffffff; 000000 ffff00 00ffff ff8000; 804000 808080 004080 80ff80; 202020 404040 8080ff ffe0a0. No personal image; intended 4x4 then 32x32 preset, actual phone crop/quantization not tested.

No physical access, firmware flashing, pairing, radio, cartridge/SD or live save writes. No other repository changed.
