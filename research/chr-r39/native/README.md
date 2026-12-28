# R39 — native FAT-chain negative/control replay and pre-dispatch gate

Offline only. No ROM output, no firmware install, no physical cartridge/SD/USB operation. This extends exact R35 and R38 overlay CPU harnesses using digest-checked source text transformations. All data sectors synthesized, all logical cartridge stores intercepted. The guard is an offline host prototype over one known FAT32 fixture, not a compiled device driver or an arbitrary-card geometry validator.

## Findings

76/76 assertion scenarios completed across DMG-B (2) and CGB-E (517): each CPU passes nine raw/guarded overlay pairs, nine raw/guarded root scan pairs, and two budget controls. 1,304 native requests reached the synthetic interception boundary. 1,264 were dispatched to the synthetic dictionary; 40 were refused before dictionary lookup: 36 guarded failures and four deliberate raw-fixture safety caps. Eight positive controls (two CPUs × scanner/overlay × raw/guarded) give unchanged positive results. Both native CPUs agree.

1. Free cluster (0) maps to LBA 1280, reserved-low (1) to 1288, both inside the partition but before first data sector 1296. Partition-only filtering is insufficient. The guard differentiates FAT metadata vs directory/file data destinations and rejects both before the provider.
2. Bad (0x0ffffff7), reserved-high (0x0ffffff0), early-EOC (0x0fffffff) and ordinary too-large cluster 75000 map to LBAs 2147484856, 2147484800, 2147484920 and 601280 respectively. All are outside partition [64,600064). Each guard refuses prior to provider access.
3. **Critical: cyclic file chains are accepted by unguarded stock overlay loader.** With cluster 11 pointing to itself or to cluster 5, native code stages 32768 bytes and reaches restore transfer 4B34; comparison of 30720 logical restore stores to intended distinct-cluster content fails. Four such scenarios (two cycles × two CPUs). Guard refuses the first repeated data-cluster LBA, after 8192 bytes staged, with E2 synthetic host status and zero restore stores. This is not execution of a modified ROM; native transfer target is a stop boundary and writes are suppressed.
4. Root scanner cycles: raw replay deliberately caps at 80 synthetic dispatches, then injects D2 to terminate. Self-cycle yields partial count 5; back-cycle yields duplicate partial count 25. Guard rejects first repeated directory sector after 19 dispatches and stops with E2, partial stock count 5, **no published rows**. Raw fixture cap is not native stock behavior.
5. Full-directory cluster at normal FAT EOC (no zero-entry marker in final cluster): stock attempts the same out-of-volume LBA 2147484920 rather than ending enumeration. The guard rejects but does not repair EOC completion; proper chain interpretation is required to correctly enumerate such valid full-directory cases.
6. Additional budget controls use budget 7 and refuse eighth request (overlay/scan, both CPUs). No restore or publication. Normal healthy controls preserve exact names (six records) and exact overlay byte comparison.

Guarded rejects: 16 partition bounds, eight repeats, four file-data bounds, four directory-data bounds, four dispatch budget. No guarded rejects reach the synthetic provider. Latched state is set on denial; raw safety cap also latches. Subsequent requests are blocked via sticky check, though the native tested call paths return immediately on first failure. No retry/recovery proof. Full output records exact LBA, count, destination, attempted/dispatched/refused sequence and contents-match, stock status, stock count/rows and physical access flags.

Limitations: known fixture geometry pinned constants BASE=64, SECTORS=600000, data start=1296, primary FAT LBA 96..695, eight sectors/cluster, WRAM cache destinations fixed. Only synthetic metadata validated externally; no actual card capacity discovered. Repeated LBA within a root scan is treated as error; materializer legitimate revisits are exempt. For general cards implement validated geometry and FAT-link semantics before live entry, including full normal EOC handling. The guard alone cannot detect arbitrary in-range wrong-but-unrepeated cluster addresses, stale data, or unsafe mapper decode. No firmware/hardware tests, and no user-supplied binaries copied out.

## Reproduce

Input SHA256 pins (checked by reused harnesses):
- R35 replay: 3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8
- R38 overlay replay: c901d54c3554fdd58e6ce7e62109671939243b1aad10c2d679874eb4bd5723f0
- Owner capture: 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd (GB Operator integrity warning remains)
- SameBoy: 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c

    python replay.py /path/to/r38/overlay/replay.py /path/to/r35/replay.py /path/to/owner-capture.gb /path/to/libsameboy.so > receipt.raw

Decode JSON with JSONDecoder.raw_decode() to separate emulator trailing notice; recorded JSON in receipt.json.gz.b64 (standard base64 then gzip), decoded SHA256 f7c37e3bf2d73f25a82af813e77f80880a849f2778579bb9f08da1b166b0ff8b. Guard cannot establish actual hardware mode, reset/recovery or save isolation.
