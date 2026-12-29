# CHR-R50 — integrate the recovered Kaico SD driver with the existing catalogue
2026-12-29. Parent 5ae04774d42b6c9b06329d71867f84bb713c9f9c (R49). User priority: sort the existing Kaico driver, no new hardware purchase. This is an offline integration checkpoint, not a physical driver release or new GB ROM.

## What changed
R45/R47 previously exercised the exact owner capture's direct sector reader; R46 previously supplied synthetic observations to the FAT32 catalogue. R50 connects them: unchanged exact stock CPU instructions now produce the destination bytes handed through the *existing* R46 sector gate, R43 framed fixture transport, R44 Reader, R43 C catalogue and R40 FAT32 geometry/chains/list helpers. No second FAT32 implementation; no X-series/Kaico register guesses, no stock cached-read wrapper and no vendor code embedded or redistributed. No deployable driver image.

The new offline provider starts an inert SameBoy session, invokes exact stock enable/init entry points 0216 and 1017, then invokes direct read routine 1283 with count=1 per requested LBA and bounded WRAM destination. It keeps actual CPU cursor, modeled controller stream state and mode shadows between requests. Only initial state is seeded; never reseeds the sector cursor between reads. Sequential reads use existing open stream, repeated/backward/noncontiguous requests restart the stream as the stock code dictates. The fixture reads bytes from a newly generated temporary regular file using R44 Snapshot; it supplies the CPU with a sequential **synthetic** SD byte stream and generates CRC16 before injected errors. Gate consumes both fixture CRC bytes via out-of-band model observation; the stock CPU still does not retrieve the final low CRC byte at the return boundary (R47). There is no independent *physical* wire CRC. The host keeps the first MBR rule and independently recomputes reference digest from the same fixture image for LBA0 and 64. Same fixture image is not independent physical provenance. No hardware commands or device open in the provider. Every external cartridge store is suppressed.

## Verified new end-to-end results
8/8 expected outcome cases; 1,540,533 actual SameBoy GB_run calls. 578 sector requests, 572 accepted, 6 rejected. Native results were generated during this checkpoint, no physical sectors acquired.

| Case | Attempts | Accepted | Expected outcome |
|---|---:|---:|---|
| SDHC DMG-B | 261 | 261 | all three files and names correct |
| SDSC CGB-E | 261 | 261 | all three files and names correct |
| bad stock command status | 1 | 0 | actual E=D2, no publication |
| token timeout | 1 | 0 | actual E=D3, cursor advances, no publication |
| modeled CRC low corruption at VBR | 2 | 1 | E=00 but gate refuses, no listing |
| modeled data corruption at later root | 15 | 14 | E=00 but gate refuses, no partial listing |
| repeated same LBA, then status fault | 3 | 2 | two fresh CMD18 requests, third actual D2, no retry |
| late file CRC | 34 | 33 | full 32768-byte C destination zeroed, rows withdrawn |

Complete listing: ALPHA.GB, Pixsel Lab Demo.gbc, GB folder containing MILO.GBC. Each mode reads 32768 + 32768 + 32769 = 98305 original synthetic fixture bytes, including fragmented chains and non-sector-aligned file. Byte-for-byte comparisons against existing R42 fixture payloads. The host catalogue requests the sectors; no cached filenames supplied and no direct image fallback in the catalogue path. All failed sessions terminally refused and subsequent read attempt does not execute any additional stock instructions. Receipt contains every requested LBA, E status, cursor, copied byte count, command count, commands and file hashes, with column keys for compact lists. No raw file content or private ROM bytes included. Fixture image unchanged from creation.

## Existing qualified source pins
Owner 32 KiB capture SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd (GB Operator integrity warning, not authenticated recovery). SameBoy 1.0.5 rebuilt pinned Pocket Milo core SHA256 b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245. See R47 CRC_REPORT.md for original source zip and compiler pinned build.
- research/chr-r45/sector_replay.py a326c17926b8596c017810314d9b15d97a2b4b15 (source callback binding pin checked by adapter; permits one extra trailing newline from export)
- research/chr-r42/image/fixture_test.py a605df62a063a1545d40b7899b216a5d175f8b15 (pin checked, reuses fixture builder without old module loader)
- research/chr-r46/sector_gate.py 0a413d029c0fa2043d06e7de54d1d6dd37e0622c
- research/chr-r43/transport/sector_bridge.py 6da6a716dc4879a7c5a40c61a1504d946463b9e7
- research/chr-r44/reference/snapshot_reader.py 770bb88cf5d742ecbff6ff300652eb83b8eb5051
- research/chr-r43/integration/catalogue43.c 3fb066da3cacebc38fe7b55eeb53709fc2e3c9d7; existing shared library SHA256 0fbb1073da3511bf70d56f8521944c9ce9075eb81403681dbe00a4e19553bdfa. Rebuild with original R43/R46 instructions.
 
Reproduce from repository root:
```sh
export PYTHONPATH=research/chr-r46:research/chr-r44/reference:research/chr-r43/transport
python research/chr-r50/test_native_provider.py /private/owner.gb /private/libsameboy.so research/chr-r45/sector_replay.py research/chr-r42/image/fixture_test.py /private/catalogue43.so > receipt.raw
python research/chr-r50/compact_receipt.py receipt.raw > receipt.json
```
Test uses only local private owner capture, exact existing sources and newly generated fixture. SameBoy may print trailing debugger message after JSON; compactor selects initial JSON.

## Remaining hardware gate
This is an integrated host reference path, not a GB-native compiled driver. The stock direct routine is still predicated on a physical mode; CPU callback supply of code/state masks the unknown mapping. R49's stock startup can write settings, 0213 is not WRAM, and error/reset/cache hazards remain. Host hard execution caps cannot be represented as physical firmware timeout protection. Physical CRC, external bus effects, safe state entry/exit, authentic recovery, and real sector content remain unqualified. No direct live provider, physical diagnostic ROM, firmware flash, mapper write, card write, save modification or wireless transfer. A software-only physical route is not established with user's existing equipment. Keep release blocked; do not repeat equivalent emulator tests as evidence of hardware access. The first hardware milestone still needs authentic mode/recovery documentation or a safely acquired actual trace with independent sector reference and verified non-persistent transaction path.
