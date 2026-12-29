# CHR-R44: stock UVC visual fallback

**Not live SD access.** Source-pinned UVC path and offline OCR stage qualified at host/fixture level only. Optional Pixsel Link visual label hints, never directory records or transfer authorization. No hardware I/O, serial opens, firmware, microSD or save writes. No actual captured frames.

## Reuse and prior evidence

Project base 6cfa78a59143ca1f905ff535fc6bb2e1e23504ab: reviewed `docs/CHR-R17_ALTERNATIVE_LIVE_CATALOGUE.md` (46baac9b3305e16cd390a568083a689fc526532e), `docs/CHR-R18_STOCK_USB_REAUDIT.md` (0f4de3eb1fc73a437876bf780dac5e0d3c6a1555), `docs/CHR-R12_WIRELESS_ROM_AND_MAGIC_TRICK_CHECKPOINT.md` (47735b1937d1ea544e1dd6280149a60243eb2f16), `research/chr-r43/entry/README.md` (5ace3e21d27607f8563f5632d6555842a59aec7c), `research/chr-r43/README.md` (311432f7458efe6b6d2451a125cebff1ab2ba98d). Reuse stock UVC rather than inventing capture. Prior Shiny Relay fork f38b41dc689741e7a51eb4917077999e754c0600 research was X7-specific and custom firmware, not a qualified Kaico driver. [Shiny Relay](https://shinyrelay.com/) uses custom firmware for wireless features. The [stock link cable](https://modretro.com/products/link-cable) supports game linking, not a proven SD service. Passive GB Interceptor observation remains unqualified.

## Exact stock source audit

[MCU v4.6](https://github.com/ModRetro/oss-chromatic-console-mcu/tree/63ed3b62b16768ad2415c9e3b865b438ca40fcc6); [FPGA v18.14](https://github.com/ModRetro/oss-chromatic-console-fpga/tree/a01aa375147943cbcd4a41f41585220d55e0c28a). All 11 fetched source files match expected Git blob IDs; exact paths, blobs and SHA256 in source_receipt.json. Reproduce with verify_sources.py and pristine trees in mcu/ and fpga/ subdirs of passed source root. No upstream source is redistributed.

- FPGA esp32t/src/top.v 349–366, 728–748 video capture comes from video system and feeds USB. usbuvcuart_top.v 558–585 capture to YUY2 and packetizer. This is pixels, not cartridge bus.
- usbuvcuart_top.v 352/354 sets VID 374E and PID high byte 01. usb_video/usb_descriptor_video.v 191–194, 751–754 sets low byte playerNum; initial zero. User observed 374E:0101 MI00 is consistent with Player 01, not fixed for every player.
- usb_video/uvc_defs.v 61–70, descriptor 340–417, uvc_control.v 15–21: YUY2 320×288 or 160×144; raw frame size 184320 or 46080.
- top.v 539–641, rtl/EMU/cartridge_interface.v 89–107: physical cart connected via emulator core with power isolation, no added MCU cart owner in inspected path. MCU main/board.h GPIO CS=5, CLK=18, MOSI=23, MISO=19, WP=22, HD=21; UART rx=10 tx=9. FPGA rtl/BSP/mem_system_top.sv 137–169 QSPI writes target FPGA memory channels, not direct cart SD.
- top.v 644–704 and 738–739 CDC DTR/RTS affect MCU reset/boot; MCU README serial interface for flashing/debug, main/fpga_rx.c 295–430 management statuses. Do not open COM/serial terminal as a passive read.

No assertion that audited source is bit-identical to installed firmware or that undocumented paths are impossible.

## Use (after separately approved actual UVC stream test)

Use existing capture tools to save three packed raw YUY2 frames of one original stock Kaico directory page. Verify visible complete text region (not cached R36C). No PNG or planar format. If extensions are omitted, crop truncates, or OCR is ambiguous, do not infer missing text. Linux helper takes ordinary saved files only; Windows compatibility not qualified. No active capture commands provided.

```
python visual_catalogue.py --width 160 --height 144 --crop 0 0 160 144 frame1.yuy2 frame2.yuy2 frame3.yuy2
```

Luma OCR uses bicubic resampling, per-word minimum confidence 75, complete safe-pattern extensions, three matching OCR lists. OCR may miss or misread names; repeated frames do not prove freshness. Frame SHA256s identify pictures only, not ROM data. All hardware, freshness, filesystem, directory completeness, ROM bytes and transfer verification flags remain false. Never use observations as paths or authorization to transfer.

```
python -m unittest -v test_visual_catalogue
python verify_sources.py /path/to/source-root
```

9/9 tests passed, including actual OCR on synthetic native/doubled YUY2 files, parser checks, partial frames, differing OCR outputs, symlink and FIFO rejection. Initially nearest-neighbor fixture OCR failed; bicubic fixed both sizes. Linux Python 3.12.16, Pillow 13.0.0, Tesseract 5.5.0 (eng), DejaVu Sans Mono fixture font. Synthetic evidence only (see test_receipt.txt).

## Proposed physical gate

Use known-working original 8 GB Kaico card; exclude D3 failing 4 GB card. Remain stock, use existing UVC viewing software only after user approves testing; record original menu page, no serial or firmware or save modifications. Keep separate from SD driver path. A future true read-only transport must produce verified directory records and actual file digest, not visual labels.
