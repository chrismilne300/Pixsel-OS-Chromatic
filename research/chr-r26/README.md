# CHR-R26 — synthetic end-to-end Kaico directory sector integration

2026-12-28. Base R25 d32ad2a70aea89f58e9f95b546c3bcf34dfe8bf8. Research only; no ROM exported, no physical writes or reads. Verified catalogue metadata is synthetic, not Chris's actual SD card.

## Result
Eight independent integration scenarios executed 756 real emulated Game Boy CPU sector transactions; 374 accepted paired sectors. The existing R25 composed caller at 0E5F and compact command at 0B0F actually emit and decode LBA packets, with bytes copied by the CPU into WRAM (not directly handed from a fixture to the parser). Fresh emulated transactions pre-set SDHC and inactive cursor; source and integrity reference are separate immutable-copy representations of the same synthetic fixture, not independent physical media.
The R17 C catalogue and adapted Petit FatFs run as host-native C via a read-only bridge, not as Game Boy CPU code in this integration. No payload files are read.
- Superfloppy (298 CPU calls): root, GB, GB/NESTED, two GBC pages, rejection of page 2.
- MBR (34 calls): root.
- Dynamic names (112 calls): directory bytes changed COLOUR.GBC -> MILO.GBC at 262144 bytes, ITEM0001.GB -> POCKET.GB, ITEM0011.GB -> PIXSEL.GB. Parser output responds to directory bytes.
- Late command TX timeout, RX timeout, token timeout, corrupt payload (64 calls each): no page published, staged bytes cleared, next page fails without CPU calls. Each had a previously successful root listing.
- Fresh session (56 calls) succeeds.
- All 756 calls: stack balanced, guard bytes unchanged, zero effective cartridge writes in the simulated bus; attempted protocol writes were intercepted, not validated against hardware.
- Separately: 10 CPU provider cases, 13 gate unit tests, original 56 host assertions with ASan/UBSan; direct bridge smoke/regression receipt 49 assertions (not CPU integration). GCC 14.2 warns about existing PFF local pointer stored in DIR; warning demoted only for this unchanged source. Python 3.12.16.
  
## Reproduce
Use a disposable host tree. No cartridge or COM port attached. Clone this repository; copy the R26 directory into a writable staging location. Stage the unchanged prior files beneath catalogue/chr-r16/fs and catalogue/chr-r17/native/src, using repository paths research/chr-r16/fs at 79a4550f0d59f6555dbc46ce1830734347dc3738 and research/chr-r17/native/src at ca4891b99f5dafc2899c030d57fd0168d9288993. Stage the R22–25 sources under cpu/prior/chr-rXX using research/chr-rXX from the R25 base (exact individual file digests in cpu/prior-pins.sha256). If sources have been retained on isolated branches, retrieve the matching pinned bytes instead. Verify both manifests:
```sh
(cd catalogue && sha256sum -c prior-pins.sha256)
(cd cpu/prior && sha256sum -c ../prior-pins.sha256)
sh catalogue/build.sh
(cd gate && python -m unittest -v test_gate.py)
python cpu/test_cpu_provider.py OWNER.zip libsameboy.so cpu/prior
python run_integration.py OWNER.zip libsameboy.so cpu catalogue gate > full.raw 2> run.stderr
base64 -d evidence/full.raw.gz.b64 | gzip -dc > recorded.raw
sha256sum recorded.raw
```
Use absolute paths for the owner-provided archive and prequalified Milo SameBoy shared library, hashes in cpu/README.md. No proprietary archive, derived firmware, game binary, or emulator binary is published. Do not run Python with optimization. Raw output contains fixture pin prints before JSON and SameBoy debugger notice after it; summary.json records exact page outputs, counts and original raw SHA256. Full original raw stdout retained compressed as ASCII; no fabricated screenshots.

## Gate boundaries / next development
Physical initialization and cartridge register mode are unproven (R17P hardware boot check was inconclusive). Real CRC/trailer framing, physical sector provenance, SD card identity, mapping, stock write isolation and full native combined execution remain unqualified. The host CRC32/reference gate must not be mistaken for a native physical CRC check. R25 remaining storage candidates are not yet proven safe native placements. The next integration is native Game Boy parser callback + bounded sector storage, then complete initialization and read-only hardware gate, before a directory-test build. No stock firmware replacement, save writes, flash writes, transfer or wireless deployment authorized. Retain prior Pocket Milo menu, custom display title, box-art conversion on sender and original filename/catalogue identity; integrate after live read gate. No additional mock UI or duplicate parser.
