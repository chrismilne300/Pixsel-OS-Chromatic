# R22 cache-wrapper repair: isolated CPU qualification

**Status:** offline emulator fixture PASS; not a release candidate or device test.

Reuse chain: owner archive SHA-256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; owner archive member SHA-256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae; R21 token_helper_replay.py Git blob c7c51e983046a72b1231b6502f208dfbeb1e1566; SameBoy library SHA-256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. Archive is unchanged. No proprietary bytes or executable firmware are emitted.

## Reproduce locally

Supply the owner-provided archive, exact pinned R21 script and qualified SameBoy dynamic library as arguments:

    python preserve_tag_replay.py OWNER.zip libsameboy.so token_helper_replay.py > preserve_tag_receipt.json

The earlier cache-disable experiment can be reproduced with repair_replay.py and receipt.json. Both receipts reproduced byte-for-byte on independent invocations of each script.

## Finding and preferred repair design

Both exact archived wrappers falsely report success if the immediately prior failed request used the same key. The baseline underlying read dispatches twice and returns D3 twice, but each identical retry takes the fast hit path and falsely reports zero. This is reproduced independently for literal and relative LBA paths.

The preferred repair model always dispatches via the original miss path, preserving stock requested-address metadata. In-memory callback substitutions alter four instruction bytes and add no code or WRAM allocation. Both wrappers execute the original instruction stream except for the conditional-path bypass and the simulated lower routine's completion. Existing stack shape, address addition and destination/count setup remain unchanged. The 24 repaired calls cover repeated failure, same-LBA retry, same-LBA success with different contents, partial failure then success, failure after success, new LBA, and wide LBA. Exact lower LBA arguments, destination C400, count 1 and balanced return verified. All statuses echoed; no stale success on failed lower dispatch. No unexpected reads or attempted non-WRAM writes. Lower routine is scripted: success writes a synthetic sector in WRAM, failure can leave an unchanged or partial buffer. No real SD I/O is exercised.

Wrapper execution counts (GB_run calls, not physical throughput): baseline literal miss/hit 43/22, repaired 39; baseline relative miss/hit 94/26, repaired 90. Cost is one real lower read per request, no caching.

The first experiment omitted tag publication; this is fixture-only and **rejected** for stock integration because direct consumers use the tag globals as address metadata. The preferred experiment retains stock tag publication even on errors: it must not treat metadata as proof of buffer validity. All downstream reads must be gated on fresh zero status from the underlying validated transfer. The CRC/SD read/loader qualification are separate gates; no release ROM or hardware procedure is offered.
