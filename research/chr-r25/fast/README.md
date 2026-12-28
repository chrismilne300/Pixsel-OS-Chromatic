# CHR-R25 — Fast command/read caller qualification
Fixture only. No hardware I/O, writable image or firmware ROM generated.

## Reuse and pins
Sources recovered from CHR commit 268aa50df360454fdc6ba293df75b73febeb7f5d:
- research/chr-r22/timeout/token_helper_replay.py Git blob bcee9c3288214ea9fe213de5115e454a058efa4f (SHA256 8a90cde2e0a7b21da3b103f7b5c8fb5427bb5629e986f7cc62127cf76d546879).
- research/chr-r22/timeout/r22_repair_replay.py SHA256 a741dd9311c7b716185da7f07d51178b31971a12f69197ee398e028123f51227.
- research/chr-r24/sd/full_command_replay.py SHA256 496ba523354e87e1ffefe01438e831a616ab1f775ba32411de362aa455856f1d (reuse assembler).
- R23 reference research/chr-r23/status/caller_replay.py SHA256 90b59e8a079dae3b0c2619818cb6333c2ea424e87a3c6b41a66359321b67b340.
- Owner archive SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455, EDGB/GBOS.GB SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae.
- Pocket Milo libsameboy.so SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c.

    python fast_command_replay.py OWNER.zip libsameboy.so PATH_TO_R22_TIMEOUT_SOURCES
    python composed_caller_replay.py OWNER.zip libsameboy.so PATH_TO_R22_TIMEOUT_SOURCES

Stage full_command_replay.py beside new scripts. Receipts normalized JSON; SameBoy diagnostic notice retained in corresponding stdout tail.

## Measured
Original 0B0F..0BD1 (195 bytes), distinct callers 0E4D CMD18 (0x52 read-multi), 1004 CMD12 (0x4C stop), 1043 CMD25 (0x59 write-multi; NOT exercised). Those callers observed via direct byte scan only. 0219 is TX-only, 021C is TX then direct RX; neither checks readiness. Simply replacing them with 021F would add RX to write-only phase. New bounded candidate preserves TX-only first eight bytes and original FF tail, RX only where original received, same response poll limit. Candidate 104 bytes 0B0F..0B76; 91 contiguous candidate bytes 0B77..0BD1. No executable storage/indirect access qualification. No extra CRC byte invented.

34 actual CPU tests (17 original +17 candidate), covering CMD18/CMD12, wide argument, raw D3, delayed response, 2049 extra-poll limit and ten readiness timeout contexts. Stock never polls status; candidate aborts at timed-out TX after exactly 65536 status reads, FF/carry, balanced stack. Healthy packet and data read/write phases exact. Physical suitability of adding readiness waits to fast path remains unproven; no deployment.

12 composed actual CPU cases: R22 repaired copy/stop, R23 guarded 0E5F caller, newly compacted 0B0F (no command-status stub). Scripted register values. Failed stop returns error and invalidates cursor, no next read command or payload writes. Start timeout maps D2, copy timeout D3; both invalidate cursor. Healthy read/stop exact packet, including wide LBA and scripted payload checksum. All register/cart writes blocked; no actual CRC framing or FAT read.

## Limits
91 candidate bytes additional to R24 286 bytes, no installed physical placement assumed. R22/R23 helpers still synthetic addresses, native CRC not integrated. Full SD initialization and caller propagation, real readiness, recovery, CRC/SD framing and write-path qualification remain open. Never authorize writes based on this fixture.
