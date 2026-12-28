# CHR-R23 — Compact SD-helper layout qualification

Source only; no firmware output, no cartridge or SD access. The exact owner archive and SameBoy build pins are inherited from R22 and checked by the reused harness.

## Main result

Preserve the original sector-copy and transmit bodies rather than relocating entire routines. Redirect only existing mode-enable call (validated count guard), token wait call (failure unwinds just helper frame) and read-tail after wait (fails closed). Preserve prior one-byte token timeout correction and bounded wait; retain original stream-stop wrapper. This reduces out-of-line helper space to 61 bytes; with the existing 48-byte native CRC checker, candidate total 109 bytes, 38 less than the previous 147 estimate.

| Candidate | Size | Fixture start |
|---|---:|---:|
| Validated count guard | 14 | 0270 |
| Token carry wrapper | 7 | 7CA1 |
| Bounded ready | 22 | 7CA8 |
| RX error tail | 8 | 7CBE |
| Stop wrapper | 10 | 7CC6 |
| Original native CRC | 48 | 7CD0 |

The first 16-byte candidate run retains two FF bytes; the second 95-byte candidate run fits exactly. These addresses are *not qualified free space* on hardware. R22 CFG found no aligned direct references, but indirect uses, data, stock loader and installed revision are not established.

## Reproduce
With the R22 timeout directory (same scripts as published CHR-R22 branch), exact owner archive and exact emulator library:
    python compact_replay.py OWNER.zip LIBSAMEBOY.so R22_TIMEOUT_DIR
With the R22 root/sector directory, including original pinned R02 reference code:
    python relocated_crc_replay.py OWNER.zip LIBSAMEBOY.so R22_SECTOR_DIR

The original test assertions are reused rather than reimplemented. Scripts check SHA256 of reused sources. Some SameBoy builds append debugger notice after JSON; split this diagnostic from JSON if needed. Receipts retain normalized JSON plus comparison metadata. Compact repair has 21/21 CPU tests; all reported semantics identical to R22 except variable execution steps (aggregate 2,632,346 prior; 2,632,357 compact). CRC checker separately relocated to 7CD0, 12/12 original vector checks and byte-identical result data relative to prior R22 receipt before adding metadata. No integrated sector+CRC trial is claimed: original vendor payload path only observed one explicit tail read. Do not imply physical wire framing. Cart-write attempts blocked by harness, 0 effective.

## Remaining gates
- 109 bytes fit only the two unqualified candidate runs and leave 2 bytes; no budget for full caller status guards or new driver. Need a qualified independent region or further reuse.
- Command stop remains stubbed; full original caller and cache consumer require error gating. CRC not connected to real transfer.
- Physical mapping, stock loader recoverability, and installed revision are unresolved. No deployable firmware or physical test is authorized or produced.
