# CHR-R23 — optional box art: PXA1 host asset conversion

Status: host encoder/decoder reproduced and tested; no physical cartridge accesses or writes. Device integration separate from this work.

## Reuse and existing practice
- Recovered user project My Little Pocket Milo UI07Q and UI07Z convert_logo.py (byte identical SHA256 3a480209e5db8645ffb81bc1efd75e5d040766cc4aca6571750d14029faa8b30; local UI07Z Git blob record 3736aa8d6895f34b72932cef07d4888b9dce30f5). Repository default branch fetch returned 404, so used existing local owner archive. Prior supplied branding PNG SHA256 fd2cd4f73c4ac9efc16bf90abddd8a57a28de9dc1029ebd2bc6621523878d5e7. Exact prior converter rerun yielded matching 6976-byte logo.bin SHA256 c3d597529c1f519809d37e4624208247c871cf9c064b0767a9d3e80db234eb98. Preserve prior routine's weighted color metric, RGB555 quantization, and 2bpp packing; removed its logo-specific regions/colors and size assertion. No standalone public project license found; scope reuse within user's projects.
- GBDK png2asset docs describe native 8x8 tile, max four colors per tile, up to eight palettes, mirror-deduplication: https://gbdk.org/docs/api/docs_toolchain.html . No installed png2asset/rgbgfx binary found. Prefer packed native tiles, not runtime image decompression.
- EZ-FLASH OMEGA DE (GBA) optional IMGS thumbnail packs are existing precedent: https://www.ezflash.cn/omegade-en.pdf . Community convention BMP 120x80 keyed by GBA four-letter game ID: https://github.com/ChimeraGaming/EZ-Flash_Guide/blob/main/Tutorials/Creating_Thumbnails.md . Not a native GB loader or directly compatible format. X7 official product feature listing https://everdrive.me/cartridges/edgbx7.html does not specify artwork; no proven Kaico/X7/Jr art format recovered. Not proof none exists.

## Fixed file layout
1288 bytes total (3 FAT sectors if aligned). No images or ROM changes in this tool.
- 0x0000–0x000f: <4sBBBBHHI (little endian): ASCII PXA1, version 1, width 64, height 72, palette count 6, payload length 1272, reserved word 0, CRC32 of payload.
- 0x0010–0x003f: 24 RGB555 LE words grouped in six palettes of four colors. Top bit reserved, must be zero.
- 0x0040–0x0087: 72 attributes; palette index 0..5, not native hardware attrs until offset by chosen palette base (recommend +2 to preserve palettes 0/1 for UI). No mirror or other flags.
- 0x0088–0x0507: 72 sequential row-major 8x8 native 2bpp tiles; low plane then high plane for each row. Tile IDs are implicit.
- 64x72 selected to permit simultaneous list and cover viewing on 160x144 screen. No claim about actual stock VRAM free space.
- R23 host-only conversion uses aspect-fit, white alpha background, Pillow MEDIANCUT per-tile candidate palettes and greedy selection minimizing this image's combined weighted error across candidate palettes; at most 24 colors across cover, four per tile. Not a global optimum; fine text/details will simplify at this resolution. Deterministic pinned dependencies Pillow 13.0.0 and NumPy 2.3.5.

## Reproduce
    python pxa.py encode owner_image.png cover.pxa
    python pxa.py decode cover.pxa preview.png
    python test_pxa.py owner_original_Milo_branding.png
Outputs are exclusive-create files; use isolated local output folder, not a physical SD card. No game assets downloaded or redistributed. Use only supplied/authorized images. ROM matching should preserve full folder and full name including extension; parser short alias behavior and long-filename support need separate qualification.

## Tests
Five image classes (solid red, native four-color stripes, transparent portrait, seeded random landscape, actual owner-supplied Milo branding), all deterministic byte-for-byte on a second conversion. 15 malformed variants per case, 75 total rejections, including invalid color or attr bits with a correctly recomputed CRC. Handpacked native-plane stripe decoding verifies bitplane and color order. No emulator evidence claimed here. Source screenshot/ROM tests are separate.
