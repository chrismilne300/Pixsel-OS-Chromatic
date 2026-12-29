# CHR-R46 — sector integrity gate and FAT32 integration

2026-12-29. Base commit acba95fec827ec50bd79227c6c9412653cb410a1 on dev/chr-r32. No physical device, no firmware, no .gb produced. This is host-only development and receipt audit; no new native CPU run. Scratch maintenance removed the prior locally staged binary inputs; existing code and evidence recovered from GitHub.

## Reuse/pins

All text input files fetched at base commit and their actual Git blob SHA1 checked locally. R40 compressed archive SHA256 bfe9d41ead749542827f6b19b64cb4df32540e4fa0ea886f64aacab89f2479e1; decompressed geometry/chain/list reused unmodified. R43 catalogue compiled as shared C library with GCC -Wall -Wextra -Werror. R42 fixture builder reused by selecting existing fixture functions and constants via AST (no old C-loader execution). No proprietary ROM or upstream source redistributed.

| Repository path under research/ | Git blob SHA1 |
|---|---|
| chr-r43/transport/sector_bridge.py | 6da6a716dc4879a7c5a40c61a1504d946463b9e7 |
| chr-r43/integration/catalogue43.c | 3fb066da3cacebc38fe7b55eeb53709fc2e3c9d7 |
| chr-r44/reference/snapshot_reader.py | 770bb88cf5d742ecbff6ff300652eb83b8eb5051 |
| chr-r42/image/fixture_test.py | a605df62a063a1545d40b7899b216a5d175f8b15 |
| chr-r45/receipt.json | 0037ebda59fee9784f14bba86f2640e777b6e309 |

## What is new

SectorGate implements a candidate observation contract, only accepting an independent reference MBR hash before first read, correct requested LBA, status 00, correct subsequent cursor, exactly 512 immutable bytes and two observed CRC16 bytes (CCITT polynomial, initial zero; big-endian). Optional reference hashes compare independently acquired sectors, not an integrity guarantee for all other LBAs. Any fault closes the gate, so a timeout with advanced cursor cannot result in resumed access; no automatic retry, no claimed physical cleanup and no commands. The CRC must come from an actual independent wire observation in any future implementation, not be recomputed from received payload and substituted as evidence. This interface is deliberately fixture-only and does not claim attestation of data source. It does not implement physical SD commands, mapper setup, CRC capture, reset or CMD12. A failed stream needs independent recovery.

Exact stock R45 entry 1283 and copy helper 0430 do not supply the full CRC observation: six modeled positive cases each copy 512 bytes, advance cursor, 515 post-response aperture reads, no exposed 2-byte CRC. Six D2 and six D3 cases reject; D3 advances cursor even though zero data copied. No physical stores in R45 callbacks. We audited the old 18-case receipt and gate-rejected its six LBA-0 outcomes (including its two positive outcomes without wire CRC). Do not interpret old CPU tests as a new hardware or emulator result.

## Actual new host results

18/18 named checks, including above old-receipt audit. Existing R42 synthetic regular sparse image -> modeled wire observation -> SectorGate -> existing R43 frame protocol -> existing R43 C reader through R44 Reader. Positive 261 observations, 3 file readbacks (32768, 32768, 32769 bytes), byte-for-byte equal to original R42 generated fixture payloads; no licensed game ROMs, no user card. 12 mount faults include D2/D3, missing/truncated CRC, corruption, wrong LBA/cursor, short payload, internally consistent wrong MBR/BPB, late directory fault. No rows published. Two late file faults each zero the entire 32768-byte C destination. Gate refuses hardware qualification and non-MBR first read; original temporary image size/mtime/ctime unchanged. Source CRC values manufactured by test harness, not obtained from a real controller. See receipt.json. Host reader uses host-sized allocation; not fitted into GBC memory.

## Reproduce

Fetch the exact dependencies above into recovered/ under their basenames; use R45 receipt.json (not R46). Decode chr-r40/source-and-evidence.tar.gz.b64 and untar into recovered/r40. Then from repo research/chr-r46:
```sh
R40=/path/to/recovered/r40
gcc -std=c11 -Wall -Wextra -Werror -shared -fPIC -O2 -I"$R40/list" -I"$R40/geometry" -I"$R40/chain" -o catalogue43.so /path/to/recovered/catalogue43.c "$R40/geometry/geometry.c" "$R40/chain/chain.c"
python test_gate.py /path/to/recovered
```

## Physical milestone gate (unchanged)

Qualify real stock mode/re-entry, actual peripheral aperture and non-NOR/non-save controller write decode with independent stock recovery. Determine whether controller validates CRC or exposes both wire bytes, then implement a bounded 512-byte read into WRAM and compare with independently acquired reference MBR. Do not send commands or install overlays while this is unqualified. Stock fast path explicitly reads one trailing byte; no invented second CRC byte, no claim that hardware doesn't handle it internally. If controller wire CRC is not accessible, an independently justified alternative (e.g. repeat-read/reference comparison) requires separate qualification and cannot be labeled wire CRC verification. Real hardware is essential; no additional fixture tests alone can close that gap.
