# CHR-R34 — owner board and SD transport risk reduction (2026-12-28)
The owner photographs in R33 confirm EPM240T100C5N, M29W640FT and LVCH162245A. U3 is now highly likely Winbond W24L01Q-70LE 128 KiB SRAM per part markings, logo, package and datasheet; not electrical authentication. See u3_identification.md.

## Static mapping inference
Exact owner capture SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd. At 02D3–02F2 the existing loader mirrors 32768 bytes through A000–AFFF in banks 18–1F. At 4C7A–4C85 it chooses staging banks 08–0F; activation 029F–02BE consumes last 2048 bytes of bank 08 and seven full 4096-byte banks (30720 bytes). Under a contiguous 4 KiB bank hypothesis, the two 32 KiB ranges fit in 128 KiB, but alias entirely in 64 KiB; five selector bits required. This is a hypothesis, not actual chip-select evidence. Battery-backed SRAM can retain data when powered off. The exact save region and NOR decode are unknown.

## Existing read gate + new offline test
read_gate_audit.py verifies R29 transport evidence and physically matched handoff CRC. Game handoff selector differs from stock SD helper. A successful modeled read previously attempted 22 cartridge-address stores, including three logical ROM-space configuration shadow writes, and 19 external RAM aperture stores. Model intercepts all, not proof of hardware safety.
replay_relocation.py reuses pinned R29 raw_native.py (SHA e77518343cbc4a2dde31b853233aa377fed379abead9336337663d96e37f1930, final native replay with --adapted) and adapt.py (SHA 786214a71695b1c4874672e61d19bde6312907285094e909f54227ac775efbb9) plus existing dependencies. In its callback-only fixture it relocates seven literal reads/writes of the logical shadow at 0213 to C1F3; this slot is reserved only in this fixture, not guaranteed free in stock firmware. Any old shadow access causes failure. The unchanged R29 test runs three LBAs on DMG-B and CGB-E with success and four modeled fault categories. 30/30 pass; 6 positive, 24 negative. All listed output fields, packet, payload hashes, steps, stack/guards and remaining bus-store counts are identical. 78 modeled ROM-space stores eliminated across 30 cases, 22→19 per success. No ROM output or actual device access.
Reproduce from local R29 dependencies and owner capture:
```
python replay_relocation.py /path/to/R29/raw_native.py CAPTURE.gb SAMEBOY.so --adapted > relocated.json
python compare_receipts.py /path/to/R29/adapted.json relocated.json
```
Receipt summary is from executed replay, not a physical SD read. Fixture replay output may contain a trailing emulator status line; compare_receipts reads the initial JSON. No proprietary binaries included.

## Stop gate / next test
Do not install replacement GBOS or issue unqualified mapper commands. Exact hardware mapping and safe independent recovery still unproven. Ask Kaico for exact 2023 OS1 GBOS/recovery and documented SRAM vs NOR mode; alternatively passive stock-menu bus capture with suitable equipment and no injection. A PC directory listing from the known-working 8 GB card can serve as ground truth, but not demonstrate live Chromatic reading. Actual live filename enumeration NOT qualified. No physical writes, no firmware flashed, original card remains untouched by this checkpoint.