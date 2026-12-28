# CHR-R35 — normal game mapper and hardware reset gate

Input is the owner-provided 32 KiB cartridge reader capture (integrity check failed), SHA256 `2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd`. R17P physically observed CRC32 `597D9828` matches the 256 bytes at 05D1; the remainder of the capture is not electrically authenticated. The following are static source findings, not execution of a physical device.

- Menu builder 55E0–563F assigns all six mapper names (596C–5989): `????`, MBC1, MBC2, MBC3, ROM and MBC5. 572B–572C writes count six. Neighboring field bounds are 8 ROM sizes, 4 RAM sizes and 2 save choices. No exposed OS/developer mode in this captured options table. In particular, setting ROM-only does not select a free SD-access mode: the stock game start route at 557E calls vector 0240 (JP 05A7), which copies 256 bytes from 05D1 to C000 and jumps into that WRAM trampoline; 05D1 selects configuration selector 7 then applies mandatory bit 3 to the mapper configuration argument before jumping to 0100. The matched physical handoff fingerprint establishes this code content, not the CPLD decode of bit 3.
- Stock SD helper 03E6 selects configuration selector 2, not 7. Applying it in normal game configuration is unqualified because BF00/BF80/BE00 may be game SRAM aliases. R34 eliminated three logical ROM-space scratch writes but still attempts 19 external memory-window stores per modeled successful read.
- Cold stock entry 0100 jumps 0280, which resets stack/interrupt state and checks logical shadow marker 0200 then proceeds to 4B34; no supported callback into previously executing game code established. This is not proof that WRAM bytes are cleared on reset.

## Hardware menu switch and Chromatic reset

The Kaico label says One Press To Menu, but no exact 2023 CPLD source/wiring has been recovered to establish what K1 signals. General cart pin reference: [Pan Docs, External Connectors](https://gbdev.io/pandocs/External_Connectors.html), pin 30 `/RES`.

Pinned official `ModRetro/oss-chromatic-console-fpga` commit `a01aa375147943cbcd4a41f41585220d55e0c28a`:
- [esp32t/src/rtl/EMU/cartridge_interface.v](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/cartridge_interface.v#L103-L105), blob `3c57ff59b16706f2a5bf4474582ebc7b3d554170`: permits cartridges to drive CART_RST low; FPGA does not actively drive it high.
- [esp32t/src/top.v](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/top.v#L214-L246), previously recorded blob `fa60189ec47c85caad67815f07bdb326cfab59cf`: enabled CART_RST monitor stretches reset for 256 cycles and routes latched_cart_rst_n into the emulator.
- [esp32t/src/rtl/EMU/emu_system_top.v](https://github.com/ModRetro/oss-chromatic-console-fpga/blob/a01aa375147943cbcd4a41f41585220d55e0c28a/esp32t/src/rtl/EMU/emu_system_top.v#L219-L227), previously recorded blob `b3fee7b3846925cdda9ce206aa99cbfdd52f45f2`: syncs latched_cart_rst_n and drives gbreset; line 321 sends gbreset to GB core. So if K1 asserts cartridge reset as a normal physical menu-return mechanism, the core resets rather than continuing a WRAM program after an SD-mode switch. No claim K1 wiring is electrically proven, nor that GB WRAM data is erased. Published design need not be bit-for-bit installed release.

## Decision

No verified ordinary-game mapper option or cooperative reset path to the stock SD register context. Do not change firmware, load an unknown replacement GBOS or issue speculative mapper stores. The next real qualification is exact vendor confirmation of mode decode/recovery (or an independently qualified, passive stock bus observation) rather than another mock catalogue. In-stock visual browsing and ordinary game launch remain user-observed capabilities; native live SD reading from a new GB game is not proven.

Reproduce `python audit.py CAPTURE.gb > receipt.json`; no ROM file emitted; no physical access. The scripts contain small semantic machine-code anchors from the user-provided capture, not owner firmware distribution.
