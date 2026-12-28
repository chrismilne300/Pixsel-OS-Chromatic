# CHR-R37: native Kaico cache failure and catalogue integrity
2026-12-28 — software-only, not a physical diagnostic or ROM.

## Reuse and provenance

The harness imports the exact R35 native scanner fixture/replay and bindings (r35_replay.py SHA-256 3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8). Only stock routines from the independently unqualified owner capture are executed; its known WRAM layout is corroborated by the R35C physical photo but the GB Operator capture is still not a verified firmware dump. Both binary inputs are pinned by the imported script. Neither the owner capture nor the emulator library is redistributed.

- Owner capture SHA-256: 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd
- SameBoy library SHA-256: 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c
- CPU models: DMG-B (2) and CGB-E (517)
- Interception: sector read function entry 1283 only. Every request/destination/status/count is asserted; the lower provider is synthetic. CPU non-WRAM writes and unapproved ROM/cart reads are blocked and counted. No physical I/O performed.
- R29 native transport evidence identified D2 as bad controller response status and D3 as token timeout. Here those statuses are simulated at the sector boundary, not regenerated in actual SD transport. A partial-copy D3 is an adversarial model, not observed physical/controller behavior.

## New result 1: raw native cache-hit false success (24/24)

Directory cache accessor 1741 compares C136..C139 against requested absolute sector. Same tag returns zero at 1765–1766. On a miss it copies the proposed tag to C136..C139 at 1767–1778 **before** calling lower provider at 1791. FAT accessor 1797 analogously compares relative FAT sector tag C13A..C13D, returns zero for match at 17BD–17BE/1829, installs requested relative tag at 17C1–17D2, then calls lower provider at 1824. Both return lower status but do not invalidate on failure.

For each cache and each CPU model, adversarial D2/no-copy, D3/no-copy and D3/128-byte partial-copy cases first warm previous payload, then fault a new request. The lower callback records the already-updated tag. The native retry returns 0 without making another provider call and exposes old/torn bytes in all 12 raw cases.

12 guarded reference cases show the proposed supervisor's fail-closed rule: invalidate both tags C136..C13D to FFFFFFFF on any nonzero status, latch refusal and publish no cache content until transport is independently verified clean. Same-sector retry is blocked before reaching native code. An explicit clean-authorized modeled retry causes a fresh read and correct payload in all 12 cases. This is **software-model confirmation**, not an actual reset/recovery mechanism, and not authorization for hardware retries.

## New result 2: catalogue fault propagation (28/28)

Native mount allocator and mount 1505, scanner 1892 and materializer 1D0B were exercised using the original R35 fixture. Both D2 and D3 were injected at each location, on both CPU models.

| Fault site | Mount return | Scan return / partial stock count | Materializer |
|---|---|---|---|
| MBR LBA 0 | Error | Not called | Not called |
| BPB LBA 64 | Error | Not called | Not called |
| First root LBA 1296 | 0 | Error / 0 | Not called |
| Second root LBA 1297 | 0 | Error / 3 | Not called |
| FAT LBA 96 during fragmented root | 0 | Error / 5 | Not called |
| Fragmented next root LBA 1320 | 0 | Error / 5 | Not called |
| First row materializer read LBA 1296 | 0 | 0 / 5 | Error |

Most significant: native scan stocks 5 locators. The first (expected ALPHA.GB) requires fetching LBA 1296. Stock scan leaves LBA 1297 (BETA.GBC) in directory buffer. After D2 or D3 fetching 1296, an unguarded same-locator retry returns 0, triggers zero new reads, and materializes **BETA.GBC in place of ALPHA.GB**. All four cases (two errors x two CPU models). This is a direct native software execution result in fixture context, not a physical listing failure.

All fault outcomes observe an empty proposed publication result; the harness does not integrate a UI. Do NOT expose partial stock count or rows after transport/scanner error or retry a failed native accessor on its own tag. A live browser should stage and validate every row before atomic publication; failed session withdraws all live names. Never apply live recovery yet.

## Run

```
python cache_faults.py /path/to/owner-capture.gb /path/to/libsameboy.so > receipt.raw
python scanner_faults.py /path/to/owner-capture.gb /path/to/libsameboy.so > scanner_receipt.raw
```

SameBoy can append an informational debugger message after the JSON; if present, separate it without changing results (Python JSONDecoder.raw_decode; preserve trailing string in emulator_notice field). The supplied scanner_receipt.json records that exact notice.

52 total cases passed, zero attempted cartridge writes and zero effective writes. All underlying data synthetic. No RD/WR command was sent to hardware. Physical SD driver entry, actual SD host status, safe mapper mode, and physical recovery remain unresolved; R36C stays a cache diagnostic and is not upgraded by this evidence.
