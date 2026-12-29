# CHR-R42 — Kaico mode boundary and exact receipt regression

**Decision:** reuse the CHR-R29 sector transport and CHR-R40 FAT32 parser in offline fixtures, but do not authorize the physical transport or a replacement GBOS.GB. No live listing or transfer observed. Normal game entry and OS-mode transport are distinct; adding a Magic Trick USB/cart-link read request cannot establish CPLD peripheral decode.

## Exact source provenance

All paths below are in the project repo, branch `dev/chr-r32`; immutable Git blob IDs also verify content. The prior owner capture SHA256 is `2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd`, marked GB Operator integrity warning, not authenticated vendor image. SameBoy file SHA is `314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c`. The ROM and CPU binary were not available to rerun in this turn; pinned historical receipts were verified instead.

| Repo path | Git blob |
|---|---|
| research/chr-r37/entry/native_receipt.json | f3beb02a998f4bdf9084f7ebc227d5c815579d80 |
| research/chr-r37/entry/cfg_receipt.json | 68cdd3de545abf6ac69f73330f867794cb8fef6e |
| research/chr-r29/transport/adapted-native-receipt.json | 9f6fe4454cbe641d2d245649a99f36d232b890d9 |
| research/chr-r29/transport/lifecycle.json.gz.b64 | 8c474de32c297f5b1938099cbf223df824570035 |
| research/chr-r34/read_gate_receipt.json | b28bbf1df0ca0d4e9ab7d054bffc6b57927de7da |
| research/chr-r34/receipt_summary.json | 79c4701e6e3506a120061a138633458fdac5e396 |
| research/chr-r37/entry/README.md | 05e7e25eaf673facf2172a99e24ddd0131991440 |
| research/chr-r37/entry/replay.py | c75b9f4f7737b8c82fdee79c05d18dad9c4d7073 |
| research/chr-r29/transport/README.md | 6a4178420f80ff6c5401badf69a2c0727a008f22 |
| research/chr-r29/transport/lifecycle.py | 2dbd3a7ae2809bf4b8d879993db6f062d2cc00fc |
| research/chr-r29/transport/native_replay.py | 815b332ef7919cfe451aa5f935b9932a20577e81 |
| research/chr-r34/README.md | 4423fd5dd3c5a02ca747fde4079dbdcebab9c9fa |
| research/chr-r40/source-and-evidence.tar.gz.b64 | dcd8df77113924fb0bb4b03a49ba904974660052 |

## Observed distinction: CPU traces vs physical decode

- R37 cold entry, before startup, mirrors 32768 payload bytes and writes two logical ROM markers. Warm marker skips that mirror; it does not prove hardware safety or persistence. Both stop at menu startup.
- R37 overlay restore is not plain RAM execution: 30,720 modeled window reads and 30,721 modeled logical ROM stores. Requires exact decode/restore evidence. The existing stock overlay path uses an existing file open and lower sector read, but its activation still modifies mapped state. Do not install unknown replacement GBOS.GB.
- R37 handoff observed via CPU replay: six modeled ROM-space stores, two selector stores, WRAM trampoline then game entry. Physical R17's CRC32 597D9828 is consistent with the capture trampoline, but cannot qualify CPLD decode.
- R34 compared handoff selector 7 to stock SD helper selector 2. Normal game map cannot be assumed to expose the peripheral. Even a read operation performs cart-window stores; if decode is wrong those could hit saved RAM instead. R34 relocation removes three logical ROM-shadow stores, but leaves **19 external window store attempts per successful modeled single read**.
- R29 fixture transport uses bounded wait and latches terminal errors. Historical lifecycle receipt shows 18 completed sector reads, 18 terminal failures, 18 native sticky refusals and 734 blocked stores, with zero effective stores. A prior owner's D3 screen does not prove this transport failed in this exact way. Modeled D3 identifies token timeout only for the tested captured routine; physical cause remains unqualified.
- R37 debug command dispatcher is not the GB link serial interface; no external host transport is demonstrated. Do not invoke arbitrary address commands, resets or guessed register values.
- R40 native scanner and FAT32 host parser are independently useful over bounded modeled sectors. R40 root-only listing filters directory attributes; actual GB/GBC subdirectories need explicit support. No CPU replay result proves actual SD access.
- Magic Trick's cartridge-facing read path and Kaico SD sector protocol differ. Reuse transport framing where authorized and maintain the read-only fixture/physical distinction. A successful host response, cached catalogue or ROM-range read is not proof of physical media identity or filesystem access.

## New R42 evidence check

`trace_gate.py` parses six exact previous receipts with SHA1 Git-blob verification, checks captured entry case/model coverage and selector ordering, validates the sector response identity/length, sticky refusal and lifecycle command order. Two historical receipts carry a terminal banner after JSON; hashes include it and parser accepts exactly that known trailer. It does not emulate or connect to a device. The backend check accepts only fixture scope; hardware, cache and arbitrary labels fail closed. Historical results are not misrepresented as new native tests.

`test_trace_gate.py` executed 18 tests in this turn; all pass. Mutations tested include wrong selector, missing entries, stale capture, altered evidence, reordered commands, mismatched LBA, short sector, failed sector exposing bytes, unauthorized command, sticky clear and false physical assertions. `trace_gate_receipt.json` captures actual validation summary.

Reproduce using six receipt files in pins table, stored with slash-to-underscore names excluding prefix research/ (e.g. `chr-r37_entry_native_receipt.json`).

```
python trace_gate.py /path/to/receipts
python test_trace_gate.py /path/to/receipts
```

## Physical status and next qualification

No device writes or reads attempted by R42. No .gb build emitted because the physical entry remains unqualified. Board-level register/selector semantics and recovery-safe mode entry/exit still lack evidence. Best next step: exact owner-supplied original Kaico GBOS.GB or vendor-documented mode transition plus recovery path; alternatively a previously agreed passive stock-menu cartridge/SD observation using suitable non-invasive hardware. Capture a known media sector through a verified mode and compare same sector hash from offline card image, then list a deliberately changed test directory without a cache refresh. Until then keep Pixsel Link fixture-only and report live backend unavailable; no user testing requested now.
