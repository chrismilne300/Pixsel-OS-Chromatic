# CHR-R39 — FAT32 geometry and LBA range gate
Offline reference only; no physical or emulated device I/O. The module never
reads or writes a device. Inputs must come from a separately qualified read-only
provider with trustworthy 512-byte logical sectors and independently established
card capacity in sectors.

## Interface and integration order
1. Call `check_card_lba(card_sectors, 0)` before requesting MBR sector 0.
2. Parse MBR via `partition(mbr, card_sectors, partition_index=0)` (same as
   `select_partition`). It returns immutable Partition fields `start`, `end`
   (exclusive), `card_sectors`, `index`, `kind`. Only then request BPB at
   exactly `start`. Explicitly select required primary partition; do not
   silently search other partitions after failure.
3. Call `validate(mbr, bpb, card_sectors, partition_index=0)` to obtain immutable
   Geometry. Its `check_lba(lba,count=1)` returns requested LBA or raises
   GeometryError (ValueError), bounding full request before lower dispatch.
   Boot sector is within mounted range but LBA0 and unused partition tail are
   not. No empty requests, negative values or wrapping.
4. Use `cluster_lba(cluster)` only for data clusters in 2..max_cluster, which
   proves whole cluster fits volume. `first_fat_start` denotes FAT0;
   `fat_start` denotes selected active FAT. `active_fat`, `fat_count`,
   `fat_sectors`, `mirrored` expose flags for a separate chain validator.
   Never report catalogue if any guard fails; publish only after validation.

## Supported profile and limitations
Primary FAT32 MBR type 0x0B or 0x0C; explicit primary index, no GPT/hybrid MBR,
extended partition traversal, superfloppy, FAT12/16 or exFAT. Card capacity limited
to 2^32 logical sectors, with exclusive endpoint allowed at 2^32. MBR and BPB
each exactly one 512-byte sector, with boot signatures. Selected partition
must exist within card and not overlap other declared partitions. Hidden sectors
must match MBR start; FAT12/16 fields must be zero. Strict 1/2 FAT copies,
1..64 power-of-two sectors/cluster (up to 32KiB clusters), FS32 version 0;
reserved extended flags rejected. Mirrored mode expects active index zero;
nonmirrored mode validates active index. FSInfo/backup sector indices may be
0/0xFFFF (treated as unspecified/not used) or within reserved sectors.
BPB volume can be shorter than partition; trailing sectors outside volume
are denied. Cluster count >=65525, max data cluster <=0x0FFFFFEF, FAT capacity
must cover cluster numbers including entries 0/1, root must be in data range.
Arithmetic uses Python integers with explicit bounds/subtraction checks.
Not a compiled C implementation or proof of same-memory native integration.

R35 fixture mount: partition [64,600064), FAT0 at 96, FAT1 at 696, data/root at
1296, 8 sectors/cluster, cluster count 74846, max_cluster 74847, two 600-sector
FATs. Malformed stock-overlay request 0x800004F8 is rejected before dispatch.
Mounted check only proves whole-volume membership; it does not prove request
is an expected FAT copy or legitimate file chain cluster, does not check
actual FAT entry contents/mirror consistency, cannot distinguish stale/wrong
SD data. Valid-in-range malicious FAT links require separate chain validator
and request/lifecycle guards.

## Reproduce
```
python test_geometry.py /path/to/chr-r35/replay.py > receipt.json
```
Tests digest-pin and extract only R35 fixture functions/constants using AST;
no emulator loading or firmware execution. Receipt: 92/92 assertions
(20 positive, 72 rejection). Includes malformed MBR/BPB, overflow/no-wrap
LBA requests, exact 32-bit endpoint and maximum valid FAT32 cluster geometry.
No user ROM bundled or emitted; no original sector writes or hardware access.

Gate still blocks live operation until actual Kaico read-only mode, recovery,
controller state and save isolation qualified. Do not install overlay.
