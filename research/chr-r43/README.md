# CHR-R43 — cartridge mode qualification, original ROM fixture and Pixsel Link
29 December 2026. Research branch dev/chr-r32. Start R42 cec52408a2787996acd25a3badb52cb00989965a.

## Summary
Three agents recovered/reused owner capture, Magic Trick transport and Pixsel Link; an integration harness combines the pinned R40 geometry/chain/LFN components, R42 WiFi client, new host-sector framing and original Pixsel ROM bytes. Physical SD access is NOT qualified. No physical I/O, firmware installs, live saves, network sockets or device writes. No deployable GBC or APK produced.

## Reuse
- R40 source archive research/chr-r40/source-and-evidence.tar.gz.b64, compressed SHA256 bfe9d41ead749542827f6b19b64cb4df32540e4fa0ea886f64aacab89f2479e1. Reuse unmodified geometry.c, chain.c, list.c and headers; catalogue43.c includes list.c for its static LFN sequence/checksum helpers, replaces the host catalogue accumulation and supports full ASCII names and nested directories.
- R42 image/fixture_test.py SFN/LFN construction helpers and exact R42 link/pixsel_readonly.py use pinned Magic Trick beta40 installer/library.py Git blob 4fc52915ef4a624667d9b08b0eb717f54f165163, pinned upstream commit 9dc18ecb9a589351354b14075f31cc36bcf046de. See transport/README.md and link/REPORT.md for additional exact source references.
- Owner PXR36C.gb SHA256 b1524504907ebf8539d3a8fa268a40212b8e1257d3f2e1bac683d5a190706c59 and PXR37C.gb SHA256 a9f121c8b4d59adff8fd3659468a0fc0da2cf1e7d51669d3b3aeceeeed22acf7, each 32768 bytes, recovered from existing user Library revision 0. Only user-owned original Pixsel payloads used; not redistributed in this repo.
- Exact owner Kaico capture (GB Operator warning) plus generated C and archive recovered; see entry/README.md. SameBoy binary reused from Pocket Milo. No vendor binary or proprietary source published. Exact upstream code references in reports; upstream GPL-3.0 obligations apply to distributed derivatives.

## Actual execution
| Suite | Executed results |
|---|---|
| Stock Load Only and mode-entry native CPU replay | 22 new + 8 exact R37 repeats; 646800 instruction steps |
| Magic Trick extracted upstream C validation | 12/12 |
| New sector framing contract | 20/20 |
| Java stream adapter | 66/66 |
| R42 Java gateway regression | 18/18 |
| Original ROM end-to-end fixture | 13/13 |
Total 159 executed checks (including regressions); 30 are emulator checks, all others host tests.

## Integrated fixture
Immutable sparse in-memory FAT32 sector map uses the reported working card's total capacity 8053063680 bytes, partition offset 32768, 512-byte sectors and 4096-byte clusters. Partition size 8053030912 bytes. FAT size chosen as 15360 sectors for fixture, not copied from actual SD; not a card dump. Root and GB directory with 45 distinct names referencing copies of two original ROM payloads; nested ROM Hacks/Research Builds path with long name; fragmented FAT chains; no user game collection copied. List and read through existing Pixsel Link Python client -> injected fake HTTP -> catalogue43 C -> R43 fixture sector protocol -> immutable sector map. CRC and SHA-256 checks match original 32 KiB payloads. Positive/epoch scenario: 39 mock HTTP calls, 706 successful framed sector exchanges; separate negative requests not included in those counts. All populated sector bytes unchanged (digest includes LBA). Root row, 45-entry directory, two-level nested long filename, three full readbacks, CRC failure closed, media absent, epoch swap, duplicate case-fold names, ancestor overlap, FAT mirror discrepancy, fresh renamed file verified.

Host-only bounds: up to 4096 catalogue rows (same upper bound as R42 client), depth eight including root, full printable ASCII names up to 255 bytes with short-name fallback for unsupported/malformed LFN; link path total <=255 UTF-8 bytes; 8 MiB nominal file bound, existing chain 32 extents and 2048 clusters; allows only GB/GBC ROM entries and non-hidden directories. Memory allocation is host-sized (~1 MiB), not suited to GBC WRAM. This is not a fully general FAT filesystem checker; only selected file/directory chains checked against ancestor directories, not whole-volume crosslinks; Unicode names fall back to aliases, and DOS short name semantics limited. No caching is claimed as actual physical listing.

R43 sector framing is proposed new fixture contract, not an upstream Magic Trick physical protocol. Java R43 adapter independently tested with synthetic payloads; not tied to the C reader on Android or an actual phone. Earlier Python client reused for integration.

## Reproduce integrated test
Use R42 image and link source folders and unpack exact R40 archive into R42 image/r40 as R42 README. Compile R42 image_reader.so per previous README (fixture helpers import that module). From R43 integration:
```sh
R40=/path/to/r42/image/r40
gcc -std=c11 -Wall -Wextra -Werror -shared -fPIC -O2 -I"$R40/list" -I"$R40/geometry" -I"$R40/chain" -o catalogue43.so catalogue43.c "$R40/geometry/geometry.c" "$R40/chain/chain.c"
python test_real_rom_fixture.py /path/to/r42/image /path/to/r42/link ../transport /path/to/pinned/magic-trick/installer/library.py /path/to/PXR36C.gb /path/to/PXR37C.gb
```
See other README/report files for native replay/transport/Java commands.

## Physical boundary and next
The exact captured stock loader's Load Only and Load And Start both enter erase/program path; replay stops before that path's writes. Load Only does not run user .gb in the privileged SD mode. The candidate owner GBOS archive previously rejected in R35 is identical, not a new recovery image. Magic Trick /cart/ reads its own NOR filesystem format, not Kaico FAT; generic read and release wrappers can write mapper state. Native SD driver remains viable only if the exact cartridge mode and peripheral decode are physically qualified, including independent recovery and safe release; no hardware command probes supplied. First real confirmation remains a single known read-only sector compared with a PC copy, then fresh directory listing and file hash, with absent media check and no cache. If physical bus storage writes are forbidden, controller command stores require careful separation and explicit authorization. A separate passive stock-UVC visible-name fallback may be investigated, clearly labeled visual-only, not direct SD data. No user testing requested this turn.
