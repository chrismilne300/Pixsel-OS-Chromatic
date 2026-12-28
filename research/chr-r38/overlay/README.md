# CHR-R38 — Native stock overlay loading contract
Offline only. Owner cartridge capture SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd (GB Operator integrity warning). SameBoy SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. Reuses exact CHR-R35 replay SHA256 3f8abb063ed5bfd22bdf348258f1c71cc8d90d3ab2ef9c814bbb3c17772aadc8. No physical I/O, SD writes, cartridge writes, firmware outputs or device recommendations.

## Contract
4BD3–4BDB requires sectors/cluster >=8 else EF. 4BDF checks marker 0201; nonzero skips overlay. 4C4C opens existing literal /EDGB/GBOS    GB (2664 mode 0); absent F0 returns normal success/no overlay, other errors propagate. 20DF computes remaining sectors ceil(file bytes/512) at 2131–2168: no exact-size guard. 4C78 loop selects eight banks 08–0F via 0246 -> 05E1 (config selector 4/value3, 6/high, 5/low). Reads eight sectors each via 23A5 nonzero mode -> 1283 at 24A0, never 1342 program transfer. Restore 0267 -> 029A copies bank08 A800–AFFF into mapped 0800–0FFF and banks09–0F A000–AFFF into mapped 1000–7FFF; 30720 logical writes, plus marker 0201=1; SP DFF0; direct transfer 4B34. First 2KiB of file is staged but not copied, only marker changes in preserved prefix. No execution of new target bytes. Actual cartridge storage decoding (volatile vs permanent) and reset/rollback/save isolation are NOT qualified.

## Results: 14/14 expected outcomes
Actual stock CPU execution on DMG-B and CGB-E, synthetic FAT32 fragmented file cluster chain 5,11,17,23,29,35,41,47... Sector provider interception at 1283, all cartridge writes captured and suppressed. Data stage is host model, no controller. No actual device touched.

| Case | Stock result | Staged bytes | Restore? |
|---|---|---:|---|
| Absent | 0 | 0 | No |
| 32256 bytes | F3 | 28672 | No |
| 32767 bytes | transfer | 32768 | Yes, 30720 mapped bytes |
| 32768 bytes | transfer | 32768 | Yes, 30720 mapped bytes |
| 32769 bytes | transfer | 32768 | Yes, 30720 mapped bytes |
| D3 injected in third file block | D3 | 8192 | No |
| FAT early EOC despite claimed 32KiB | D2 provider | 8192 | No |

**Bounds flaw:** early FAT EOC is misinterpreted as a cluster, causing native attempt at LBA 2,147,484,920 (0x800004F8) rather than rejection at filesystem layer. Synthetic provider returns D2, not actual device behavior. Real transport supervisor must reject bad/early EOC, cluster overflow, and out-of-volume/partition requests BEFORE controller dispatch. Partial staging not rolled back in fault model. Exact/short/long size result shows stock sector-count guard accepts slack and ignores oversized tail.

## Supplier ZIP layout
Vendor GBOS SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Its own 029F destination 0216 and 02A2 source A216, entry 08E5, whereas owner 0800/A800 and 4B34. Vendor 4B34 JP 08E5 may be compatibility stub, intent/ABI unqualified. Owner-preserved first 2KiB differs at 597 bytes, 583 differences in vendor low destination 0216..07FF. Loading vendor upper file under owner preserved prefix would mix mechanisms; do not assume compatibility. No checksum/header/authentication validation observed in exercised load path.

## Reproduce
python replay.py /path/to/chr-r35/replay.py /path/to/owner-capture.gb /path/to/libsameboy.so > receipt.raw
python compare.py /path/to/owner-capture.gb /path/to/vendor.zip > comparison.json

Use JSONDecoder.raw_decode if emulator appends informational notices. R35 harness imports unchanged. Test receipt stops before overlay executes. No user/vendored binary emitted. Ordinary GB entry remains unable to access stock SD mapper; overlay route is logically proven in fixture but not a physical read-only path (mapped cartridge writes). Must not install until exact hardware decode, volatile-only staging/restore proof, original recovery independent of overlay and save isolation established. No device testing requested.
