# CHR-R74 — actual R07 and official stock file integrity

**Offline artifact integrity passed within the checked record scope.
Hardware remains HOLD.** Exact three owner-supplied files read in place.
No source modifications, recompile, bitstream changes, programmer, SD,
cartridge or device operations. No raw file or payload published.

## File fingerprints

Real owner files match the R72 receipt and release metadata without
substitution. Official v18.14 text FS 7,465,794 bytes; R07 FS 7,197,666
bytes; R07 BIN 895,376 bytes. The binary is byte-for-byte equal to
MSB-packed R07 FS (not bit-reversed). Official packed reference is
928,574 bytes with its own SHA-256. Exact fingerprints in
file-inspection.json. Both images target GW5A-25 0x0001281b, revision A
in comments, CRC enabled, security enabled, compression disabled,
done bypass disabled, SPI address zero. All twelve header records are
identical, all initial slot records identical, and final command sequence
identical. 113 of 11,072 main configuration frames identical; 10,959
different as expected for a separately routed design. Shared USERCODE
1337D00D is not diagnostic identity. Stock actual image was generated
with tool 1.9.12.03; candidate 1.9.12.04.

## Independent frame audit

Apicula's public CRC-16/ARC implementation and frame writer provide
the standard polynomial and row/reset conventions. Its reader skips
GW5A CRC verification; therefore we implemented a separate, read-only,
empirically validated exact-format checker for these files. Four pre-sync/
sync records excluded for initial CRC, SPI address record excluded,
subsequent rows carry six FF bytes from prior padding. For BSRAM first
block, two FF bytes carry from the preceding modelled slot; subsequent
blocks start fresh. Stored CRC little-endian.

| Record kind | Official stock | R07 |
|---|---:|---:|
| Main frame CRC passes | 11,072/11,072 | 11,072/11,072 |
| BSRAM frame CRC passes | 7,168/7,168 | 5,888/5,888 |
| Main terminator CRC | 1/1 | 1/1 |
| BSRAM terminator CRC | 1/1 | 3/3 |
| Later slot record CRC | 2/2 | 2/2 |

35,200 aggregate main and BSRAM frame CRC passes; zero mismatches in
checked frames. First auxiliary slot's initial CRC seed is not
independently recovered: exact slot content is identical in both files,
not marked CRC checked. No claim of exhaustive vendor decoding, full
bitstream-to-netlist equivalence, independent device verification, or
board electrical safety. The R73 security-readback limit is now confirmed
by the actual headers; no protected stock data altered or circumvented.

Tested standard CRC-16/ARC vector, synthetic good and bad payload, valid
original input and 10 in-memory tamper rejections across header, grid,
padding, CRC, slot, memory initialization, end markers, and UserCode.
No mutated firmware written. See tamper-tests.json.

## Next bounded milestone (proposed CHR-R75)

The offline file review is no longer a blocker; do not repeat compilation
or ask for additional build logs. Physical recovery is a different check.
Stage a **stock-only recovery rehearsal**, subject to explicit owner
approval, before considering USB03/custom SRAM. This should establish
stock normal boot/version; qualified stock JTAG detect; whether the
configuration can be restored by the audited no-file reload path or a
normal full power cycle; and the same observed stock identity afterward.
No new firmware file is loaded, no flash erase/program, no SD/cart access,
no generic updater, no external-flash dump (R73 established that it alters
volatile configuration and SPI operating state). The owner has a later
model with an official rechargeable pack; power/thermal and exact strap
remain physically unqualified and any proposed test must account for
them. A stock-only rehearsal is not proof of recovery after a modified
design, not full installed-flash equivalence, and not approval for USB03.

Prior R70/R72/R73 remaining issues: actual board power/reset/strap,
opaque reset contract, native QSPI crossing, independent recovery and
protected SRAM readback. Need a documented, justified separate decision
on whether a deliberately scoped *own* security-off candidate plus a
qualified device/tool verification strategy is required. Don't modify
official image or blindly waive the gate; no generic programmer invocation.
If physical evidence/qualification cannot be obtained, a dedicated
development fixture or vendor-supported recovery strategy is the safer
route. No device operation performed.

## Reproduce offline

From this directory, with exact private source files in local storage:

    python ../chr-r73/inspect_fs.py /path/to/stock.fs /path/to/evt1_x2.fs /path/to/evt1_x2.bin
    python audit_frames.py /path/to/stock.fs /path/to/evt1_x2.fs /path/to/evt1_x2.bin
    python test_frame_checks.py /path/to/evt1_x2.fs

Public technical references:
- https://github.com/YosysHQ/apicula/blob/2b32dffbbb0cb0d88b0b3f5e62e5e819d1f0889a/apycula/bslib.py
- https://github.com/YosysHQ/apicula/blob/2b32dffbbb0cb0d88b0b3f5e62e5e819d1f0889a/apycula/crc16.py
- https://cdn.gowinsemi.com.cn/UG714E.pdf
- https://cdn.gowinsemi.com.cn/UG290E.pdf

All three actual files remain private; only derived evidence and scripts
are published on the private research branch.
