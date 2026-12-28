# CHR-R28 — cold-window identity route and reuse review
2026-12-28. No physical access, USB, flash, SD or save operations.

R18 owner R17P receipt records ordinary game boot, partial WRAM CRC match, full CRC difference and inconclusive mode (dev/chr-r18 docs/CHR-R18_R17P_PHYSICAL_RECEIPT.md blob 469fa54453bce0e6dae7455157418147c250bab2). R27 safety report at 6d86f809b1ca9a792fd4c0978d3ce444cb2f776c documents no qualified physical recovery or entry map.

Independent reverse-engineering of a different EverDrive-style clone reports a powered-up ROM window mapping a 32 KiB boot image at the high end of flash: [Part 1](https://bitwise.bperki.com/2026/03/06/fixing-an-everdrive-clone-part-1/) and [Part 2](https://bitwise.bperki.com/2026/03/06/fixing-an-everdrive-clone-part-2/). This is not identification of Chris's Kaico; replacement/programming methods are excluded. [Part 3](https://bitwise.bperki.com/2026/03/06/fixing-an-everdrive-clone-part-3/) reports revision-dependent electrical behaviour; do not hot-swap or use the repair workflow. A documented genuinely read-only cold fixed-window capture without flash detection or mapper/control writes from a suitable standalone reader could resolve boot-image identity. No reader qualified for this cartridge yet. Require separate reviewed device-specific procedure.
 
[Kaico product/support](https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart) identifies retail product for ordinary SD use but supplies no internal mapping. Manufacturer confirmation preferred. [FlashGBX](https://github.com/lesserkuma/FlashGBX) supports ROM backup and potentially write-capable chip detection/flash operations; generic dump steps are not enough. [GB Operator support](https://www.epilogue.co/support/hardware/flashcart-support) distinguishes SD-loading EverDrive-style carts from rewritable carts. Neither establishes Kaico SD access. No device purchased or connected.

## Offline comparison
compare_cold_boot.py reads already-obtained ordinary local files only. Verifies exact owner archive/member SHA256, rejects nonregular files, requires two distinct file identities and exact 32768-byte captures. Compares all bytes; reports digests/counts/coarse regions only, not firmware/serial data. No masking. Distinct files are not proof of independent acquisitions.
- EXACT_WINDOW_MATCH: byte equality to supplied reference, not proof of physical mode.
- CONSISTENT_DIFFERENT_WINDOW: captures agree but differ from reference. No inferred compatibility.
- INCONSISTENT_CAPTURE: repeatability failure; stop.
- REFERENCE_ONLY: no capture supplied.

```sh
python -m unittest -v test_identity.py
python compare_cold_boot.py OWNER.zip
# Only after separately qualified acquisition:
python compare_cold_boot.py OWNER.zip existing_cold_read_1.bin existing_cold_read_2.bin
```
Eight automated synthetic tests passed. Actual owner archive verified in reference-only mode, header checksum valid, member SHA a4f92e99...6ae. Keep actual device dumps/receipts private. No live capture.

## Magic Trick existing development
Exact public revision [4d97fc3443cebc16c7ac40987d10abf8e5731c6d](https://github.com/agentichunter-blip/magic-trick/tree/4d97fc3443cebc16c7ac40987d10abf8e5731c6d) retrieved. README blob bef9a4a3ac9ae5091839dd557ce3355ae4a28f31, installer/README.md blob fe32690b9ef882ca66713621cf576c3b2dc67b5d, docs/recovery.md blob e19763d2f8ccbf3f45be97af9abdfc54e691427a.
- Authors describe beta.39 installer, ten systems/five FPGA cores, art/title library, wireless SD transfers and programming of supported rewritable Game Boy ROM flash carts (tested MR.TETRIS), including NES/SMS. Existing box-art and replace-ROM metadata workflows remain candidates for licensed reuse; avoid duplicating them.
- SD transfers target Chromatic SD storage; game-cart transfers target supported ROM flash, not documented direct access to Kaico microSD. Cited tests do not qualify Kaico. Cart programming changes ROM and may affect saves; excluded.
- Installation rewrites MCU/FPGA. Recovery documented but hardware evidence is third-party, not Pixsel verification. Do not install under current stock-firmware preference. Preserve as later separately authorized route to multiple systems and transfers. No firmware files fetched.
