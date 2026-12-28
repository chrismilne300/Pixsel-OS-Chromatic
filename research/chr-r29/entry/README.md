# CHR-R29 — installed terminal handoff corroboration (static only)

Scope: already-supplied owner capture and its generated C translation; no physical device access, no ROM/firmware export, no writes. Capture was made by owner using Playback and reported failed integrity; C generated from this capture is not an independent capture and has no tested runtime dependencies.

R18 photo report (dev/chr-r18 docs/CHR-R18_R17P_PHYSICAL_RECEIPT.md, blob 469fa54453bce0e6dae7455157418147c250bab2) documents real WRAM CRCs 597D9828 (full 256B) and 3DE6E51B (prefix16). The reference archive at 05C6–06C5 had EE9F73DB full CRC and the same prefix16; prior R18 analysis found a one-byte hypothesis but did not know whether it was actual installed code.

The owner capture's native 05C0–05D0 copy routine points to 05D1. Its semantics are 256-byte copy through an 8-bit decrement loop into C000–C0FF then jump to C000; nine source features corroborated by supplied generated C; no C code executed. Copy source 05D1–06D0 has CRC32 597D9828 exactly matching the earlier physical full WRAM capture and same prefix as observed. Compared byte-for-byte, the two 256-byte copy sources differ at exactly one byte offset 0x14, matching the independent pre-existing R18 prediction.

This is strong evidence for the captured installed handoff fragment, not a cryptographic identity of all firmware. Only one archive readback was supplied and Playback warned of failed data integrity. All other code paths are not independently verified by this comparison.

## Entry constraints

User's ordinary diagnostic executes after the stock loader changes mapper state (six control writes in 05AC–05BD) then copies the trampoline into WRAM. The first sixteen copied bytes execute configuration writes to BF00/BF80 and jump to the game header at 0100. This is a **transition out of stock OS execution**, not an established SD-enabled environment. C bitfield in the loader comes from the caller's input; prior physical C=00 is a register observation only. The old CRC mismatch now has a concrete explanation; it does not establish cart registers' behavior after transition.

The stock OS driver executes in a different established context, including ROM-space stores and explicit BE/BF control writes. Ordinary homebrew cannot assume the old OS routine bytes are still fetched at the same addresses, or that the BF/BE bus decodes to the same device (versus SRAM, flash, or no device). New capture does not supply CPLD HDL, read/write register semantics or safe mode transition. No ordinary .gb SD access path qualified. No active mode-guess, alias probes, hot swap, external RAM test writes, marker clear, firmware override, or recovery claim. Independent read-only setup documentation/passive trace and hardware compatibility review still required.

Safe next diagnostic, **not released here**: update R17P to distinguish owner-capture/archived reference/unknown 256B and prefix CRCs, still no cartridge I/O or serial writes, preserve handoff snapshot before startup globals/OAM. Existing exact capture match is already recorded; repeating mere CRC diagnostics need not delay emulator transport work. Can model post-handoff read gate as blocked by default and keep synthetic fixture mode clearly distinct.

Run:
    python verify_handoff.py OWNER.zip 'Flashmaster Pro.gb' 'Flashmaster pro.c'
The script emits metadata only; receipt contains private capture identity. Do not publish raw binaries or generated C. No actual-device execution, SD read or save operation.
