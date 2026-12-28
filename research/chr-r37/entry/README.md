# CHR-R37 — captured stock entry path and execution boundary

Input owner-capture SHA256 `2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd` (GB Operator integrity warning; not factory-authenticated). SameBoy SHA256 pinned in script as `314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c`. These are source/offline experiments only. No physical hardware, ROM output, save edits, firmware writes, USB communication or SD commands.

## Exact entry states

| Path | Capture addresses and semantics | Offline result |
|---|---|---|
| Cold boot | `0100 -> 0280`, initial stack DFF0, interrupt disable; `028F` checks marker 0200. If not A5, `0294` calls `02CA` and the stock loop mirrors 0000..7FFF to banked A000..AFFF (logical banks 18..1F), then stores marker A5 and boot argument into 0200 and 0212; `0297 -> 4B34`. | 32,768 captured payload bytes observed in callback model, two marker writes, destination 4B34. |
| Warm boot | A5 marker skips mirror; `0297 -> 4B34`. | No modeled cart selector/window writes. |
| Overlay restore | `0267 -> 029A`; copy staged bank 08 A800..AFFF to 0800..0FFF (2 KiB) then 09..0F A000..AFFF to 1000..7FFF (7*4 KiB). Set 0201=1, stack DFF0, `02C7 -> 4B34`. | 30,720 modeled reads, 30,720 logical overlay stores plus one marker. No owner ROM bytes altered. |
| Normal game launch | `54F9 -> 0240 -> 05A7`; reset mapper via six ROM-space stores; copy capture bytes `05D1..06D0` to C000..C0FF, then `05CE -> C000`. Trampoline selects mapper config 7, ORs required bit 3 into mapper parameter, then `C00D -> 0100` with A=11. | 256-byte equality check, six modeled logical stores and two selector stores; stops before game executes. Physical R17 saw CRC32 597D9828 of this prefix; physical mapper decode unknown. |

Native CPU path replay executes exact capture instead of reimplementing the loops. Both DMG-B and CGB-E pass all four path scenarios (8/8); native SameBoy callbacks suppress **all** cartridge-window and ROM-space stores and provide synthetic read data where needed. All observed logical store addresses are model effects, not physical SRAM/NOR decode. No stock firmware is launched past 4B34 or handoff 0100. In particular marker A5 is not a proof of mirror hardware safety; no user device test is implied.

## Cold startup and overlay gate

`4B34 -> 4B78` calls `0216` SD transport initialization entry and `1017` disk init, then `1505` FAT mount. If `0201 == 0` it attempts overlay open at `4C4C`; otherwise skips (`4BE4 -> 4C12`). At `4C5B`, the open call `2664` receives mode zero (existing file only), using path `/EDGB/GBOS    GB`; at `4C64` status F0 returns success without copying, any other nonzero status returns error, and success loops across eight logical banks of eight sectors each. `4C94` calls `23A5` using nonzero mode selecting its `1283` lower-layer read path (`24A0`) rather than its program-transfer branch (`2468`). `4CAB` invokes `0267` overlay restore (no return to caller). Native overlay code jumps back into cartridge-mapped 4B34, not arbitrary WRAM. It needs preserved first 0x0800 bytes plus staged overlay, exact mapper decode, and recoverable boot source. The logical source/store patterns are not sufficient to establish those physical effects. **Do not install the archive GBOS.GB or guessed overlay.**

## Debug protocol is not a qualified read-only execution path

The owner capture includes a stock menu poll function `5028`, with direct calls at `4B52`, `4CDB`, `4D27` and normal input poll `7341`. It checks cart-local communication status through `0231 -> 04EC -> 050A` and reads through `0237 -> 04CC`, all using cart-local memory window BE80. The recognized loader-entry branch `5055 -> 0252 -> 0307` is a command dispatcher. Its branches support arbitrary CPU-address read/write, arbitrary cursor address, block transfers and reset-to-0280 (`039D`), but contain no direct jump-to-supplied-address command. This is not the Game Boy link serial register interface (FF01/FF02), and not proven to expose a USB route on this Kaico PCB. No authorized external host interface, electrical transport, command allowlist or safe hardware mode has been established. Do not probe these commands; arbitrary writes would violate project safety constraints and read-only requirements. No exploitation or memory corruption path is proposed.

## Direct control flow inventory

Recursive conservative direct control-flow traversal rooted at 0000, 0100, 0216, 0267, 4C4C, 5028 and 54F9 resolves 18,665 instruction starts. Only direct transfer outside cartridge ROM is `05CE -> C000`. No reachable JP HL instruction, invalid instructions or overlaps. The six raw E9 bytes in capture are immediate operands or displacements (not reachable JP HL). Call targets and both conditional branches traversed; calls conservatively assumed to fall through. This is not proof against arbitrary return-stack manipulation, alternate physical memory banks, unobserved content or interrupt/reset behavior. The direct jump reachability result rules out a second obvious ordinary stock execution entry in this specific capture, not every imaginable mechanism.

## Decision

Retain R36C as passive display. Native stock catalogue logic and read transport are already recovered; ordinary launch always enters claimed game map, overlay restore has unqualified physical side effects, and debug transport is inaccessible/unqualified. Further software-only tests cannot prove actual CPLD decode. Best next evidence is exact vendor-documented register map/entry/exit and recoverable original image, or an agreed passive bus observation with no target writes. No pending requirement for the user to test now.

## Reproduce
```
python audit.py '/path/to/owner_capture.gb' > cfg_receipt.json
python replay.py '/path/to/owner_capture.gb' '/path/to/libsameboy.so' > native_receipt.json
```
`d_source.py` (adapted prior CHR-R35 disassembler) reads supplied binary by path. No protected input binary is included. The native source is adapted from CHR-R35 replay infrastructure.
