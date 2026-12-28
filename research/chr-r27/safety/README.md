# CHR-R27 independent safety audit — source-pinned emulator research

Date 2026-12-28. No device contacted, no device writes or firmware emitted.
The existing owner's archive and stock physical observation are not sufficient to
identify installed physical memory types, controller register semantics, or safe recovery.
Do not treat the new native parser/transport test as hardware-ready.

## Exact previous evidence, preserved not duplicated

- R20 `research/chr-r20/staging/CHR-R20_STAGING_AND_RECOVERY.md` blob
  `6686cb62ce306bf27415b0c8906244ecdc0686d4`:
  - Initial backup loop fills software staging banks 18–1F (32 KiB), SD loader stages
    banks 08–0F. Software-distinct numbers do not prove physical non-aliasing.
  - Activation copies 32,234 bytes to logical ROM-space starting 0216. Static
    coherent-plane model finds 35 live-overwritten code bytes 02A7–02C9,
    first affected fetch 02AC after 151 stores. Separate fetch/write-plane
    assumption has zero such hazards, but that assumption is not proven.
  - Conditional marker-clear route 026A→0767 copies 256-byte erase/program-shaped
    code into WRAM. Not an independently qualified reset or backup/recovery path.
    Do not invoke it for diagnostics. Removing file and power-cycling is not
    established recovery following arbitrary OS override.
- R21 `research/chr-r21/abi/CHR-R21_KAICO_READ_ABI.md` blob
  `2d62455f1526fa8c0ca523961986efa7776a2c87`:
  ordinary read 0E5F direct caller sites 136D, 1400, 2082. Nominal ABI:
  stack return, LBA u32 LE, destination u16, count u16; result E, assume all
  AF/BC/DE/HL clobbered. 655 instruction bytes in aligned root footprint, all
  inside loader-overwritten region, zero retained-prefix dependency bytes.
  Thus arbitrary replacement can't expect the old routine to remain callable.
  Generic file-open reaches write-capable graph; use bounded ordinary read only.
  Original timeout stack corruption and cache false-success were dynamically
  reproduced; repaired routines in R22–25 are simulated, not physical.
- R21 `research/chr-r21/diagnostic/README.md` blob
  `b8232cadb6175d1085cd3936433429e8617f29b7`;
  prior native selector and paired-provider with known reference gate; same
  synthetic sector represented separately, not physical independence.
- R19 `research/chr-r19/paired/README.md` blob
  `c63db9a5b76a57a12ee091f3076136406f14e8ba`: no live attachment by default,
  only compile-time fixture adapter; no file-read/write/seek paths linked.
- R25 exact baseline revision `d32ad2a70aea89f58e9f95b546c3bcf34dfe8bf8`: 175
  combined regressions, guarded fail paths, compact helpers, but CMD25 write
  caller not tested, shared init not continuous, one observed trailer byte,
  unknown real CRC and readiness semantics.
- R26 exact baseline revision `df07e6305412bfe3cc677074eadd71f47de80da2`:
  actual emulated CPU transport with host C FAT parser, artificial backend
  resetting each call to inactive cursor. No hardware initialization, stop,
  live card or electrical framing qualification.

The owner's boot image R17P was inconclusive about mode. R18 alternative
static CRC hypotheses do not establish archive equality or map identity.
Known owner archive SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455,
member EDGB/GBOS.GB SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae.
The archive identity is exact; installed identity is not.

## New measured safety evidence

Run without Python -O:
```sh
python audit_r26.py /path/to/R26/full.raw
python audit_attempted_bus.py OWNER.zip /path/to/libsameboy.so /path/to/R26/cpu
```
R26 original raw SHA256 65d845949507ef1dec75499f6741b6800a576d5ce87f68742b4b03ffb2c343e0;
recover using R26 evidence/full.raw.gz.b64. Audit independently matches every
gate request to its CPU read records; checks command LBA, payload digests,
exact copy sizes, sticky fault and cursor, range, budget and guarded returns.
Four deliberately corrupted logs rejected by auditor. **756 transactions,
374 accepted pairs, 385536 copied bytes including intentionally corrupted data,
3 failed CPU calls, 4 failed gate calls, 4 suppressed subsequent requests,
16613 attempted cart writes blocked by simulator.** No actual device write,
but not zero software write attempts.

Second harness derives only two instrumentation additions from exact R26 source
SHA256 5700cad427658a78a264682b4644d4a4c203bfb49ebbdd7a9c9ba885d094ecfd. Replay:
two successful reads, TX timeout, RX timeout, token timeout, nonzero response,
corrupt payload. All guards assert. Total 128 blocked write attempts over
seven calls, addresses 0213, BE00, BF00, BF80, eight unique address+instruction
sites. No write value table retained. In particular 0213 is a logical ROM-space
store in routine control path; a cartridge may implement it unlike emulator.
All writes were suppressed; the receipt cannot establish any of these writes
as safe or physical register semantics as accurate. SameBoy library hash
314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c.

## Native integration acceptance boundaries

1. Fixed cursor/shadow C000–C004 and any mode state must not overlap globals;
   independently mapped full pair buffers, stack and guards. Preserve caller
   ABI, count exactly 1, E status, interrupt/mapping state, balanced stack.
   Check real linker/CPU addresses, not source interpretation only.
2. A complete pair is the unit of disclosure; reserve budget for both reads
   before starting. Both complete buffers equal reference bytes. Detect late
   failure/changed data/mismatched LBA and clear staged output; no old rows or
   repeat physical callback after sticky failure. No cache success substitutes
   for reading the card twice. Use pinned fixture reference/metadata allowlist.
3. A software cursor invalidation is NOT physical CMD18 stop/cleanup. R26's
   fresh backend per transaction resets cursor because synthetic session is
   freshly invented. In one continuously executing CPU/provider, either model
   separate backend resets explicitly (synthetic only), or verify guarded
   CMD12 and readiness between independent pair reads and at session exit.
   Failure in cleanup invalidates even an otherwise good payload. A real
   session may still be active after software fault; prohibit reuse and do not
   prescribe marker-clear or blind recovery.
4. The existing R06 geometry policy and R20 bounded metadata chain planner are
   separate gates. Native geometry preflight is valuable but does not establish
   mirror agreement, full directory traversal (including links past end
   marker), or exclusive metadata allocation. Independently bound the LBA
   interval with overflow-safe arithmetic and the directory read budget.
   Preserve R17 parser (SFN only), keep payload read/seek/write disabled.
5. Simulated attempted register writes must be checked and blocked; verify
   all actually executed code paths, no unexpected ROM-space/external writes,
   no executable/native artifact issued for real hardware. Distinguish
   emulator write suppression from physical write safety.
6. R25's synthetic trailer framing and reference hash do not prove physical
   CRC16/CRC bytes or SD electrical status. Do not just add a second electrical
   trailer read on hypothesis. Real init/SDHC versus byte-address negotiation
   must be independently verified.

## Physical gate still needed (not authorized to execute now)

Obtain exact installed PCB/controller/BIOS/OS identity (manufacturer-backed
identification preferred); documented read-only ABI or independent evidence of
entry/map/volatile execution and safe reset/recovery. No solder, no speculative
overlay or firmware installation. Normal launch of a ROM and normal return to
stock menu do not demonstrate safe override. A passive non-driving hardware
capture could inform addressing/readiness behavior if equipment and user
authorization exist; do not prescribe electrical probing or disassembly.

Only after physical qualification and separate authorization, independently
establish immutable known sector reference from disposable media with verified
backup/no live save; safe exact entry, bounded read and stop/cleanup, two
independent reads of one approved known sector matching every byte and verified
real framing; confirm stock recovery and unchanged media. Do not progress to
directory listing on missing evidence or mismatch. Subsequent FAT32 metadata
read-only listing independently qualified. Transfers and any device writes are
separate later gates, not in this checkpoint.
