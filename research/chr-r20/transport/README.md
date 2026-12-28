# CHR-R20 — bounded offline frame + paired catalogue bridge

28 December 2026. **Host fixture only. Not an installable cartridge ROM, hardware driver or firmware.**
No physical card writes, cartridge register calls, vendor code execution, serial port, USB or radio operations.
The archive is used only as corroborating static provenance.

## Exact inherited work

The owner-provided Kaico archive SHA-256
`c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455`
and its 32 KiB vendor GBOS.GB member SHA-256
`a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae`
were independently rechecked directly from the ZIP without executing or modifying its contents.

R19 static loader contract identifies an ordinary-buffer read during existing menu/SD boot
staging. R16 identifies the vendor multi-sector read roles (start, readiness polling,
token, payload, stop); the original routine has unbounded polls, shared controller writes,
and no demonstrated CRC validation. These facts motivate a bounded validation layer,
not a claim that the vendor exposes a safe callable single-sector hardware ABI.
R17P's CRC mismatch leaves normal game launch mode unproven.
A working menu-mode model does not establish physical persistence, mapper selection or
recovery, any initialized SD addressing mode, timing, identity, card capacity or installed
firmware equivalence. No new raw register recipe or vendor command implementation here.

The bridge uses exactly these inherited components:

- R02 sector verifier, SHA-256 `ea4de4badaa48390fcdde8d0c12b0c7e4566dfaf8a29eb1e3bbdc862cd13459d`.
  The verifier rejects wrong logical request/address, busy timeout, R1 error/timeout, token
  error/timeout, short/extra payload, and CRC mismatch. Its declared poll counts are fixture
  policy; not physical timing values or approval to invoke the command.
- R06 FAT32 model, SHA-256 `739a9025a12b897c7646aec5e3c1696e43ec8cf09d763ace401689e0e039c806`.
- R16 synthetic directory sectors (no ROM or save content), exact source pinned in run.sh.
- R19 paired C provider, and R17 native C catalogue/Petit FatFs integration, exact sources
  pinned in run.sh; R19 preparation script verifies the original Petit FatFs Git blobs.
  R19 permits only fixture attachment at compile time; compares two independently
  obtained 512-byte sectors, enforces the metadata allowlist and sticky error handling,
  and rejects changed sessions or disconnected sources.
- Existing R19 preparation applies its inherited no-file-read/seek Petit FatFs
  configuration. No disk-write or filesystem-write symbol is linked in the host model.

## New work

`frame_transport.py`: scripted in-memory frame source and transactional reader. Open returns
a complete synthetic frame atomically or fails. Each accepted open creates an independent
frame and has exactly one cleanup attempt, on valid or invalid data. Return bytes only
after exact reused R02 validation and successful cleanup. These open/close semantics are
new conservative fixture policy, not an inferred physical ABI.

`test_frame_bridge.py`: ctypes callbacks route the unchanged, compiled R19 provider into
the new scripted channel, the original R02 verifier, and the unchanged R17 catalogue.
Never use this fixture attachment or the modeled addressing mode as a production driver.

`run.sh`: verifies exact source SHA-256 and Git-blob pins, compiles the genuine
C catalogue and provider with GCC warnings-as-errors and UBSan, runs tests, and removes
its temporary host build. Run with the three source directories available:

```sh
./run.sh /path/to/chr-r16/fs /path/to/chr-r17/native/src /path/to/r19-provider-work
```

The third directory contains R19 `prepare.py`, `r19_provider.c` and `r19_provider.h`.

Actual `test_results.txt`: all 7 unittest groups pass with no UBSan error, covering
superfloppy and MBR FAT32, simulated byte addressed and block addressed logical frames,
nested catalogue rows and independent positive root paired read counts of 14/17/14.
12 injected frame failure types are tested; every accepted read closes exactly once;
all failing catalogue results are all-zero and sticky, including CRC-correct pair drift,
identity change, disconnect, bad geometry access and directory-cycle case. Specifically,
the 27 accepted reads for bad frame modes all close, and refusal to open the failing
frame yields 26 open/close operations. Invalid requests cannot stage output.

Optional `compare_allowlist.py` compares the fixture channel's entire-capacity allowed
LBA predicate to a separately implemented R20 metadata planner over the same R16
fixture. Both MBR and superfloppy exact-set matches pass (nine and eight LBAs respectively).
The catalogue bridge itself is intentionally unchanged by this comparison. Exact set
equality does not establish independent physical sectors or a hardware allowlist; it
does show that the pre-scripted fixture did not grant any additional LBAs.

```sh
python3 compare_allowlist.py /path/to/chr-r16/fs /path/to/r20/metadata.py
```

## Remaining gates

Do not expose live card reads until a physical read-only menu-mode provider can establish
exact installed revision and controller ABI, read/write mapping (including implicit
writes and persistent effects), independently validated card addressing and geometry,
physical deadlines and safe cleanup, media identity, and stock recovery without touching
the live cartridge. No real file listing or transport from the user's Kaico is proven.
