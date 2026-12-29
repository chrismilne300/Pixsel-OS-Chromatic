# CHR-R47 — two-sector boundary/CRC observation

Recovered exact owner capture (32 KiB, GB Operator integrity warning; SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd). Reused R45 Python native callback harness (Git blob a326c17926b8596c017810314d9b15d97a2b4b15); exact owner code runs without patching. Recovered SameBoy 1.0.5 source archive from user project Pocket Milo UI08E Source and SameBoy ZIP, member tools/sameboy/sameboy-core-1.0.5-pinned.zip SHA256 acf9b3438f656090af1157b827a7812d90d16f4a1afbe38382f15308563289aa. New shared binary compiled with GCC 14.2.0:
```sh
cd SameBoy-master
gcc -shared -fPIC -O2 -DGB_INTERNAL -DGB_VERSION='"1.0.5"' Core/*.c -lm -o libsameboy.so
```
Binary SHA256 b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245 (different from R45). No vendor code, capture, or emulator binary included in GitHub. Host callback models a byte stream, not the CPLD, physical SPI timing, CRC unit or media. All external stores suppressed; no device access.

## New execution
6/6 cases (models 2 DMG-B and 517 CGB-E; valid two-sector stream, incorrect first CRC, changed second payload with original CRC), 22,404 actual CPU instruction steps. Each calls exact 1283 with count 2; one modeled CMD18, 1024 bytes copied into WRAM, bounded destination guards and stack checked. Correct CRC of first sector deliberately ends in FE; it is not confused with token. Every case including mismatched CRC and corrupted second payload returns E=00 with cursor +2. Both models mirror results. Trace uses read callback PC after instruction.

| Byte position (1-indexed) | Callback PC | Meaning |
|---:|---|---|
| 1 | 043F | First dummy read at 043E |
| 2 | 041E | First FE token poll |
| 514 | 0445 | Last first-sector payload byte |
| 515 | 044A | First CRC high (read at 0449) |
| 516 | 043F | First CRC low FE (discard at next 043E) |
| 517,518 | 041E | Next dummy and FE token |
| 1030 | 0445 | Last second payload byte |
| 1031 | 044A | Second CRC high |
| 1032 | Not consumed | Last CRC low still pending in model |

This explains R45's 515 aperture reads after command response and extends R44's invalid-CRC result. With this sequential-byte model, CPU code does not verify CRC16 and does not explicitly consume final low byte before returning. This is **not** a conclusion about actual Kaico electrical semantics or hardware CRC checking. A real controller may differ. Never label a success status as integrity evidence. R46 wire-CRC gate still requires both independent wire CRC bytes or separately qualified alternate integrity evidence. Do not re-create CRC by computing it from received data and claim it came from wire.

## Reproduce
```sh
python crc_boundary_replay.py /private/owner-capture.gb /private/libsameboy.so > receipt.raw
```
Parse initial JSON via json.JSONDecoder().raw_decode (some builds append emulator banner). Receipt committed as crc_boundary_receipt.json, script derived from prior exact R45 replay with source-pin checks, not an on-device executable.
