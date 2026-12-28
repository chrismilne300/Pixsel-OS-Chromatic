# CHR-R20 — Native overlay handoff, emulator only

**Scope:** Original fixture data and original synthetic resident-prefix code, based on the statically established R19 handoff contract. This is not a hardware diagnostic, a replacement cart operating system, a firmware updater, or a direct Kaico SD driver. Nothing here should be copied onto a cartridge's SD card or renamed GBOS.GB.

## Reused work

- CHR-R19 paired native menu, transport wrapper, retained R15 Pocket Milo tile assets, R19 paired sector provider, R17 PFF catalogue, and R16 synthetic sectors.
- GBDK 4.4.0 archive SHA-256 `8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad`.
- SameBoy v1.0.5 source revision `ea667ad79aa28409f034b1fd6da7304e1844750d`; shared-object hash in receipt.
- Exact per-file dependency checksums in `dependency-sha256.txt`.

## Handoff

R20 relinks existing C code at 0940 instead of 0200; at 08E5, an original startup stub masks interrupts, selects WRAM bank 1, clears C000–DFFF, sets SP to E000, resets the relevant display registers, and calls the relocated GBDK/SDCC initializer at 5620 before calling main at 1FE6. R19's wait_vbl_done call is replaced with a simple LY polling function to avoid relying on a retained interrupt-handler ABI. The existing R19 screen label remains unchanged deliberately.

The emulator's original synthetic prefix has an illegal D3 poison opcode everywhere not explicitly needed for metadata and a test handoff stub. All RST and interrupt entries remain poisoned. At 0100 the synthetic prefix jumps to the test handoff stub, which dirties 8192 bytes of WRAM with A5, sets synthetic registers and stack, and then jumps to 08E5. An offline host-side composer models the recovered copy bounds 0216–7FFF and marker write 0201=1; the real vendor loader is **not** executed or emulated. Exactly one prefix byte differs after the copy: 0201. Source-prefix bytes are independently poisoned and discarded. Synthetic header art is not the Nintendo logo or original vendor header.

The 32KiB composed image exists only in process memory via SameBoy's buffer-loading API. Build script deletes its transient compiler-linked intermediate on exit. Do not publish any .gb or GBOS binary.

## Results

Replay command (arguments are local dependency paths):

```sh
./run.sh /path/to/gbdk /path/to/libsameboy.so /path/to/r19/menu /path/to/r17/native /path/to/r19/paired
```

R17 native generated build fixture and R19 asset/reference screenshots must already exist; use their original scripts if needed. Python 3 and Pillow required; atlas uses DejaVu Sans from its normal Debian font path. Results from rerun: both emulator models (DMG 2, CGB 0x205 in GB compatibility mode) passed 63 assertions: 56 original navigation/state assertions and 7 handoff/runtime assertions. DMG: 806 frames; CGB: 808 frames. Both models had:
- exactly one execution at 08E5, at gsinit 5620, and at main 1FE6;
- 8192/8192 WRAM bytes equal A5 on entry, 1679/1679 linked DATA bytes equal zero on main entry, 76-byte observer zeroed, and initialized data matches ROM initializer bytes 0100;
- marker 0201 reads as 1;
- no instruction execution in retained 0000–0215 after 08E5;
- zero CPU writes to cartridge addresses 0000–7FFF and A000–BFFF; zero serial data/control writes FF01/FF02. This is an emulator instrumented CPU audit, not a physical bus audit.
- nested folder navigation, ROM details, parent navigation, wrap and paging, reset/retry, no ROM execution;
- 14 screenshot pixel comparisons against R19 paired fixture passed. Additional return-to-root screens captured. Atlas is a labelled composite of actual emulator screenshot pixels.

The receipt is `evidence/menu-receipt.json`, with tool hash, lifecycle, image hashes, and overlay composition evidence. Test logs are in `test.log`, `visual.log`, and `run_receipt.txt`. Compiled link map and symbol listing provide additional reproducibility evidence, without a ROM binary.

## Limitations and next gates

The native UI and relocated startup are now proven *in the original synthetic memory model only*. Real Kaico memory mapping, safe loader entry/exit, loader execution, bus-side registers, cartridge-specific microSD read operations, and real filesystem listings remain unproven. Fixture names are not the user's SD card contents. This test does not establish that flash is unwritten by stock loader, that a vendor cartridge can safely execute the replacement menu, or that any physical write is permitted. Recovery/physical safety gate remains closed.
