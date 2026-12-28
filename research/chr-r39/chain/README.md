# CHR-R39 — strict FAT32 chain preflight reference

The R38 native overlay replay demonstrated an invalid early-EOC chain could issue an out-of-volume LBA. This independent reference preflights the whole chain before exposing **any** file/directory data extent. It is Python host-only, not a drop-in cartridge patch. No physical access, no writes, no firmware output.

## Interface and policies

- Construct exclusively from geometry obtained by validate(mbr,bpb, trusted_card_sector_count) in R39 geometry.py; caller supplies read callback returning exact 512-byte sectors.
- ChainPreflight.plan(g.root_cluster) or plan(start, kind='directory') builds whole root/directory chain until EOC. plan(start,kind='file',size=N) demands exactly ceil(N/cluster bytes) clusters, then EOC. A zero-byte file accepts start cluster zero only. Overallocated chains rejected conservatively; may exclude unusual but readable media.
- Bounds check first/next clusters, FAT sector offset, partition/volume/card bounds before every read; FAT32 high nibble masked. Free/reserved/bad clusters, loops, early EOC, excessive length, mirror mismatch and sector failures rejected. With mirrored FATs, compare normalized 28-bit entry values; with active FAT flag, read only active copy. Last file extent trimmed to ceil(N/512) total file sectors. No file/directory payload reads in preflight.
- Per-chain host ceiling of 65,536 clusters and caller-set smaller budget. Caller must enforce catalogue-wide row and total-memory limits; this is not a complete filesystem scanner or cross-link checker.
- authorize(plan,lba,count) allows only requests contained within one validated extent, using exact Plan instance minted by this session. All minted plans revoked on any chain-validation fault; future plan attempts fail without I/O. Caller must use this method on every data request, latch its own transport on failures, and discard session on reset, card change or any filesystem mutation. The reference has no trusted card/media identity; a read-only stable snapshot or exclusive frozen session must be separately guaranteed to prevent TOCTOU. It does not guarantee invalid or stale data cannot be supplied by a faulty controller. No data read authorization can prove real device mapper safety.
- FAT chain validation does not parse directory entries, LFN, file names or payload data, and does not detect cross-links between separate files/directories. Before catalogue publication, caller must separately validate entry ranges, sizes, intended paths and transport status, and withhold the complete catalogue on any error.

## Tests

Run python test.py PATH_TO_R39_GEOMETRY.py PATH_TO_R35_REPLAY.py PATH_TO_R38_OVERLAY.py > receipt.json.
The runner executes just the explicitly selected fixture builder AST definitions from exact pinned prior R35 and R38 overlay scripts; no supplied ROM inputs, emulator or physical device used. Prior fixtures from R35 and R38 exercised unchanged (root, fragmented root, 32 KiB overlay, truncated overlay and 32 KiB + 1 byte). Adversarial fixtures derived from those images in memory.

39/39 expected outcomes, 13 accepted, 26 rejected; 97 simulated FAT-sector reads, zero data reads, zero physical operations. Invalid cases cover malformed starts/links, bad/free/reserved values, early EOC, loops, high-bit masking, FAT-sector boundaries, mirrored FAT failures, active FAT selection, oversize/overallocation, zero-length semantics, budget, volume capacity, and outstanding plan revocation.

Geometry verified by independent R39 module; no assurance physical card capacity, mounted-mode or write isolation is established. Native integration would be future work; don't install or execute firmware based on this software result.
