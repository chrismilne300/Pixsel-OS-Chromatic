# CHR-R10 — externally generated FAT32 diagnostic fixture
27 December 2026. Offline host test only; no live cart, SD card, device/port, save, mount or firmware access.

Exact source commit: [5f2fde37c1f608d879cba72ecaf1ee9d236f3897](https://github.com/chrismilne300/Pixsel-OS-Chromatic/commit/5f2fde37c1f608d879cba72ecaf1ee9d236f3897). Hosted run [52147564031](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52147564031), job 161250677438, success. Actual log excerpts in [CI receipt](../evidence/CHR-R10_EXTERNAL_FAT32_CI.txt).

## Test and boundaries

The exact existing R02 paired-sector checks, R06 FAT32 geometry, mirrored-FAT and root handling and R09 fixed-alias bounded file digest were reused unchanged. All three source hashes checked in CI. A separate host-only harness, with no user path arguments, creates a 64 MiB scratch regular file, formats it with dosfstools 4.2-1.1build1, writes the original R09 text via mtools 4.0.43-1build1, and independently extracts it via mcopy. The fixture generation writes only disposable host files. No mounting, loop devices or physical device operations. Two read-only opens capture an identical bounded prefix from the image; the existing R02 fixture functions generate synthetic SD framing/CRC from the captured bytes, not actual SPI reads. No arbitrary image or live path accepted by the harness. SHA-256 of the full image before extraction and after verification identical. Wrong expected digest rejected.

| Result | Observed |
|---|---|
| Original R02 / R06 / R09 methods | 20 / 15 / 21 PASS |
| Image size | 67,108,864 bytes |
| Format | FAT32 superfloppy; 512-byte sector, 1 sector/cluster, two 1009-sector FATs, 32 reserved sectors, 129022 clusters, root 2 |
| Bounded prefix | 2178 sectors |
| Fixed PIXSEL.TXT | 1103 bytes, 3 clusters, 3 data sectors, 17 paired reads |
| File SHA-256, both extractors | a2b9f0ec7402afcbe19ecc5728f692137c91d79e22c13e324c2941e8e18e2e29 |
| Full image before and after SHA-256 | 03ac5a8be6156304f50b5f8c8ab77d20e9628cb6014d7ab6b8b604b5f26f7411 |
| Wrong expected digest | Rejected |

The raw image hash is a receipt for this particular run (filesystem timestamps may vary). The original file content hash is stable. This is one tool-created unpartitioned image; existing synthetic MBR, fragmented and corruption cases remain separate; no general FAT32 mount or write support. No card init, physical sector reads, bus timings, cart driver qualification or recovery procedure demonstration. Do not run on a real card. The intended physical diagnostic remains a fixed maximum 4096 byte original file and digest only, with an independently qualified read transport, disposable media and separate user approval. No actual device write authorised.

## Reproduce

Use Ubuntu 24.04 and Python 3.12, install dosfstools and mtools, check exact inherited source hashes per the workflow, run the three existing diagnostic suites and then `python3 diagnostics/chr_r10_external_fat32.py` with no arguments. The harness deletes its private temporary directory after the test.
