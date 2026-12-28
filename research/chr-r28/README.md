# CHR-R28 — read lifecycle, FAT guard and catalogue memory qualification
Date: 2026-12-28. Experimental branch dev/chr-r28 based on R27 commit 6d86f809b1ca9a792fd4c0978d3ce444cb2f776c. No physical device operations or hardware-test ROM release.

## Results (independent experiments, not a single integrated physical stack)
- [Lifecycle](lifecycle/README.md): 24 native synthetic scenarios across DMG-B and CGB-E; 46 calls, 20 CMD12 and 26 CMD18; 24 successful sector copies; 930 intercepted writes, 0 effective. Sequential reads retain stream, repeat/jump explicitly stop/restart. Timeout flag and sentinel boundary fixed; 36 of 39 available bytes used.
- [Geometry](geometry/README.md): 26 assertions and 24 records each on DMG-B and CGB-E; same records from 734 actual R25 driver calls on CGB-E with older synthetic per-read cursor reset. BPB, FAT mirror, invalid link and cycle rejected. Preflight uses fixture-known directory starts; generalized live discovery not qualified.
- Memory: relocated GBDK OAM shadow from C000 to C800, eliminating 159 workspace, 5 cursor and 2 selector mismatches in standalone CGB-E negative/positive test. Actual OAM matches all 160 bytes. Independent R19 catalogue direct synthetic-fixture regression: 56 native assertions and 1679 frames; root, nested folders, pages, selection, ROM metadata; 0 cart/serial writes. No live transport in this menu regression.
- [Identity and reuse](identity/README.md): archived Kaico boot image comparison tool, 8 synthetic tests, reference-only receipt; no physical boot dump. Magic Trick pinned and reviewed; stock firmware preservation rules out its installation currently. Existing wireless/gallery workflows are reuse candidates, not Kaico compatibility.
- Root cross-check: exact decoded compressed traces equal originals; local lifecycle and geometry SHA256 manifests pass; receipt invariants match above.

## Evidence atlases (actual SameBoy, private Library)
- CHR-R28_OAM_SameBoy_Atlas.png SHA256 a9a3a0db07042aae31f3e351438bf6a95390e17c9b6ad61f2dc15a3a11db5e66.
- CHR-R28_Catalogue_SameBoy_Atlas.png SHA256 7088ca7474e8ad1f5e5cc6a67127bc8a295b7238ef0089d151fa855b44342eee.

## Next gate
R29: combine new continuous lifecycle, guarded generic directory discovery, and relocated catalogue UI; exercise true native CPU overlay with fault cleanup and no cursor resets. Requalify memory with integrated stack. Preserve custom name and box art metadata from previous work; no art conversion/transfer hardware claim. Physical boot identity, controller map, ready/busy/CRC semantics and recovery remain unverified. A known suitable standalone reader or manufacturer mapping/recovery information may help close the identity gap; do not connect or operate a reader until a model-specific method is reviewed. No physical SD writes, device flashing, game launch or save manipulation.
