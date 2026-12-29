# CHR-R45 — exact Kaico sector read entry and data-copy loop

Date: 2026-12-29. Reuses CHR-R29 native transport and R44 exact-capture replay; previous repository checkpoint 661e684318deec42637c9d0c48beaf0e366f82f7. Owner GB Operator capture (32 KiB, integrity warning, not factory-authenticated) SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd. Addresses below are offsets/CPU addresses in this specific capture, not verified entry points in a normal game mapper.

| Captured address | Role |
|---|---|
| 1283–1341 | Sector-read wrapper: four-byte LBA, two-byte destination, two-byte sector count (little endian stack arguments after return address); result in E |
| 1246–1282 | Address scaling (0203 bit 0; if clear shift left nine); issues CMD18 via 0F54 |
| 0F54 | SD command transaction |
| 022B | Jump vector to 0430 |
| 0430–0452 | Multi-sector read/copy helper; HL destination, C count, B wraps 0 to 256 pairs |
| 0417–042F | Poll BE00 for FE data token; bounded wait, D3 on timeout |
| 0442/0444 | Read two data bytes per loop from [DE], DE=BE00 |
| 0443/0445 | Copy to destination and increment HL, 256 pairs per sector |
| 0446–0447 | Decrement B, branch to 0442 |
| 1401–143B | Stop existing stream (CMD12, wire byte 4C); invalidate cursor, **not** a byte-read helper |
| 1342 | Separate write-path entry, excluded from this replay |

Observed command packet for fixture LBA 12345678 hex (SDHC flag set): FF 52 12 34 56 78 FF FF FF. Cursor C125–C128 is updated before data receive. BE00 is the observed data aperture; BF00/BF80 and 0213 are observed control/shadow locations; actual electrical decoding unqualified. The fast path does not itself verify CRC16; stock helper reads one trailing byte explicitly at 0449, and R44 showed modeled invalid CRC acceptance. Do not infer real device CRC checks or exact electrical timing.

## New exact single-sector test
Original R29 raw native script reused, adapted code disabled, SameBoy binary pinned to R44 SHA256 55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d. Added per-PC bus and copy counters, changed modeled trailing bytes to FF FF. No vendor code redistributed. No physical USB/SD/cartridge I/O. Each intercepted external store returns false, so no actual cartridge writes.

18/18 cases passed (two CPU models DMG-B and CGB-E x three LBAs x three fault cases), 1,989,270 executed CPU steps. Six successful cases each compare all 512 bytes and destination guards. Six command rejection and six token timeout cases copy zero bytes.
| One-sector result | E | Copies | Other findings |
|---|---|---:|---|
| Success | 00 | 512 | 2181 steps; 515 post-response reads; 22 blocked external store attempts |
| Bad command status | D2 | 0 | Cursor invalid |
| Token timeout | D3 | 0 | Cursor incorrectly advanced by one; 65,537 post-response data reads |

Write callback reports PC after instruction (copy sites 0444 and 0446 each 256 times), corresponding to disassembled stores at 0443 and 0445. Read callback PC likewise differs from instruction start. Full receipt and source accompany this note. Reproduce using python sector_replay.py OWNER_CAPTURE.gb PINNED_SAMEBOY.so; parse first JSON object, ignoring trailing SameBoy banner.

## Physical gate
This is exact captured CPU logic running against a modeled peripheral, **not** a successful read of the user's actual microSD. A normal game-mode GB ROM does not necessarily expose the stock SD aperture. A CRC-checked single sector to WRAM, independently compared against the backed-up working 8 GB card, is the next milestone before mounting FAT32. Do not invoke stock overlay loader (R44 demonstrated staging/restore stores), use a mystery GBOS, flash, or issue unqualified physical control-register stores. Preserve existing firmware and saves. Physical entry/mapping and exact recovery remain unqualified.
