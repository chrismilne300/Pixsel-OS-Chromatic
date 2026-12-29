# CHR-R47 — stock Kaico SD enable, initialisation and first-sector chain
2026-12-29. Base 7564294b44b74b950ea6af5bc7cb1ed51452a553 (CHR-R46), branch dev/chr-r32.

## Result
Recovered the stock SD enable path from the exact owner's 32 KiB capture (SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd, GB Operator integrity warning; NOT independent authenticated firmware recovery). Three agents investigated stock controller enable, menu/mode entry and independent board/upstream evidence. Root investigated two-sector CRC boundary. Reuse prior CHR-R29/R37/R43/R44/R45/R46 code and exact receipts; rebuilt the existing Pocket Milo pinned SameBoy 1.0.5 core rather than implementing a CPU. No physical device attached, no card bytes physically read, no game firmware/Chromatic flash, no soldering, no physical bus stores, no saves modified, no deployable ROM.

## Exact stock control flow (capture addresses; NOT executable instructions for a live unit)
- Stock startup converges at 4B34, dispatch calls 4B78. At 4B79 it calls 0216, which jumps to 03A0 (SD enable). Three logical stores: BF00 selector 02, BF80 value 02, then 0213 shadow 02. This is exact captured software, not authenticated physical decode.
- 4BAD invokes 1017 (disk initialisation); only success proceeds to 1505 FAT mount at 4BC6. The existing sector reader 1283 then uses 1246/0F54 and 0430 to obtain data. CMD18 transport uses block or byte addressing according to initialized 0203 state.
- Exact init followed by first read at LBA0 or 7, using resulting flags/shadow/cursor without reseeding after init, was executed using a modeled peripheral. Do not assume these addresses or mode are accessible from a normal loaded GB ROM.
- Stock startup has a unique statically resolved SD-enable entry; cold/warm paths in a captured stock map are not physical mode reentry proof. Normal game-launch changes mapping; stock Load Only also enters the cartridge programming path (R43).

## New executed evidence

| Suite | Results | CPU steps |
|---|---:|---:|
| Stock enable + SD init + initial read chain (DMG-B/CGB-E) | 32/32 | 1,196,076 |
| SD reset and normal launch prefix (DMG-B/CGB-E) | 18/18 | 1,054 |
| Contiguous two-sector CRC boundary (DMG-B/CGB-E) | 6/6 | 22,404 |
| **New CPU total** | **56/56** | **1,219,534** |

Additional static entry audit: 18,665 distinct reachable instruction addresses; prior R43 30 native cases audited, not counted as fresh execution. Independent external-source Git blob checks and prior receipt audit are in evidence/. Every CPU test uses exact owner callback-supplied instructions; cart effects blocked or unattempted, and modeled SD response/command calls explicitly labeled. A passing negative test means the expected unsafe behavior was reproduced, not that the software is safe. No physical or real SPI timing evidence.

12 successful first-sector cases each copied exactly 512 bytes into bounded WRAM; data matches deterministic model reference. LBA0 verified across SDHC/SDSC/legacy SD/MMC paths, LBA7 across SDHC and SDSC. Command argument scales LBA7 to 0x00000E00 for SDSC versus 0x00000007 for SDHC. No actual SD card bytes. Read chain uses exact stock enable/init/read routines, not a rewritten protocol; the harness supplies synthetic boot and SD model and invokes routines at their stock addresses.

## New qualification blockers
- Initial successful disk init sets cursor to 1; in the no-active-stream model a first request for LBA1 skips both CMD12 and CMD18, times out D3 and advances cursor to 2 despite copying zero bytes. R46 MBR-first rule avoids this specific modeled hazard, and all faults must terminally quarantine a session.
- Existing init reset/ready handling and status checks are not sufficient safety verification: stuck-ready busy wait can hang (outer harness stops), CMD58 R1=01 with modeled OCR high-capacity bit is accepted, stale stream CMD12 timeout ignored. See enable/ report.
- Stock launch ignores SD-reset helper return C0; no clean release is established. Mode-entry audit and native reset tests in entry/.
- Both valid and invalid CRC modeled two-sector streams return E=00; CRC high read at 0449, low discarded at next 043E before token poll, final low remains unconsumed in sequential model. Hardware CRC verification/stream behavior unknown; R46 independent wire-CRC gate remains unresolved. See crc/.
- The original capture is not an authenticated recovery image; exact physical decode, safe volatile register writes versus NOR/SRAM, and game-to-stock mode reentry are not confirmed. No guessed register writes or custom overlay test supplied.

## Physical next milestone (actual sectors, no fabricated evidence)
1. Obtain exact board-revision documentation or passive acquisition of stock menu cart-bus and SD SPI activity using a suitable external no-solder interposer, with no command injection. Verify controller enable and response order, actual mapping/exit, identify which stores impact flash and SRAM; obtain independent stock recovery before any active tests. An ordinary ROM cannot safely assume stock addresses remain mapped.
2. Independently capture MBR reference from the backed-up working 8GB card on a PC (existing R44 regular-image reference tool); retain hash privately. This is a reference only, not Kaico readback.
3. Only after hardware mode/release and controller-store safety are established and separately approved under the no-write constraints, exercise one bounded LBA0/512-byte read into WRAM, independently compare entire sector and verify CRC or separately qualified equivalent. No live save/flash/SD content modifications. Physical acceptance must include absent-card/fault and return-to-stock negative tests without unsafe state changes. Until then block deployment and file transfer.

Full detail and repeatable offline sources/receipts in enable/, entry/, crc/, evidence/. Reuse exact Git blobs specified there; SameBoy source archive from Pocket Milo UI08E (nested zip SHA256 acf9b3438f656090af1157b827a7812d90d16f4a1afbe38382f15308563289aa), rebuilt GCC 14.2.0 lib SHA256 b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245. No input vendor/owner binary or upstream source redistributed.
