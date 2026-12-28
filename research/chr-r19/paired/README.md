# CHR-R19 paired sectors: new read-only backend contract

This module replaces no production flashcart firmware. The existing unqualified Kaico stub remains protected. R19 paired provider is compiled without a live attachment route by default; only R19_OFFLINE_TEST provides a fixture transport setter. To integrate real hardware, separately prove read-only controller semantics, time bounds, allowed metadata sectors, validated FAT32 geometry and cluster-chain bounds, session identity and recovery. Callbacks must perform two independent reads, not cached copies; byte comparison does not certify electrical CRC or protocol itself.

The R17 native catalogue source and pinned Petit FatFs from R16 were unchanged (temporary unbanked build and no read/seek/write APIs). The fixture generator, exact R02/R06 and PFF blob hashes are reused. The test creates temporary sparse regular files only, populates generated FAT32 metadata, then reads each approved sector through two independent pread calls. Uses no physical device files and no owner SD data. Data is only exposed after full-sector equality and identity checks. Bounds, allowlist, sticky errors and 1024 physical-sector-read budget (512 pairs) prevent partial output. Maximum static pair buffers 1024 bytes. Host sanitizer suite passed 1076 assertions including valid superfloppy/MBR, nested and fragmented directories, metadata counts, invalid offsets/LBA, read mismatch, identity drift, IO failure, disconnected provider, cycle and budget. A non-test object has no transport attachment or disk-write symbol. GBDK 4.4.0 lcc successfully compiled the non-test provider to an object (not linked or executed in native menu at this checkpoint). No claim of live SD data.

Reproduce: stage R16 fs as documented in research/chr-r16/fs/README.md (exact upstream sources and R02/R06 diagnostics), and R17 native/src. Copy this directory to a disposable build location, then run:

```sh
bash run.sh /path/to/staged/r16/fs /path/to/r17/native/src
```

See run_receipt.txt. ASan/UBSan enabled; LeakSanitizer disabled for sandbox. Real hardware can only be enabled after separate qualification. No GBOS override, cart/SD/write commands or physical saves touched.
