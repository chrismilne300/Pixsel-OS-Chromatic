# CHR-R17 Native FAT32 catalogue — fixture-only qualification

**Status:** genuine Game Boy executable listing **synthetic ROM-resident sector metadata only**. No Kaico SD provider is implemented. The non-interactive internal test ROM is NOT a live card-directory listing and should not be offered as a hardware reader. It performs no actual SD commands, serial commands, save access or electrical transactions.

## Reused development and provenance

- R16 pinned Petit FatFs from RodrigoCard/TXTReaderGB commit b473b93aa8e83988a23dc35e83aa2093d51cf00b, with inherited license and ChaN notices. Exact Git blob pins (verified by R16 code):
  - src/pff.c c581a5bdeee88d790c5b26ec79ac6b88b3dc39f5
  - include/pff.h 78e9e50cc34730cf13a52c9f6503fae042fb7709
  - include/pffconf.h 2146c201173afe7cba8cb82a4ac3193419e6daca
  - include/diskio.h a1430d17b7ce0d158a9b8b205c633b4d823e4825
  - LICENSE 0570f8ba54384ba8ac0bd798c4f65a9c5c50f238
- Only bank-0 compile adaptation (remove BANKED annotations and pragma), disable file read and seek; directory parser algorithm unchanged, write remains disabled. FAT32 only.
- Inherited R16 nested/fragmented directory fixtures and pair verifier from R02, geometry model from R06. Added 12-item synthetic pagination case. No actual commercial ROM contents in fixture; only synthetic directory metadata.
- SameBoy v1.0.5 from previously qualified R15: source commit ea667ad79aa28409f034b1fd6da7304e1844750d; shared library SHA256 dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879. Original minimal bootstrap, no retail boot ROM, memory write audit.
- Official GBDK-2020 4.4.0 Linux x64 archive: https://github.com/gbdk-2020/gbdk-2020/releases/download/4.4.0/gbdk-linux64.tar.gz ; SHA256 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad. Bundled lcc 2.0 dated 2025/05/19 and SDCC reports 4.5.1 #15267 (measured version).

## Reproduce

Given R16 staged directory containing unchanged r16_catalogue.py, diagnostics/chr_r02_sector_model.py and diagnostics/chr_r06_fat32_model.py plus pinned upstream/txt, extracted GBDK and the pinned SameBoy library:

```sh
./build_and_test.sh /path/to/r16/fs /path/to/gbdk /path/to/libsameboy.so
```

Requires Bash, Python 3 and gcc with ASan/UBSan. Local R16 staging in /tmp/chr-r16/fs. The script verifies exact pins, generates sparse fixture patches, builds host and genuine 32 KiB mapper-0 (no external RAM) Game Boy ROM, checks linker symbols, executes both models, audits writes and emits evidence. LeakSanitizer disabled only because sandbox ptrace prevents it working; no heap allocation by catalogue. Native test ROM is internal, not a hardware deliverable.

## Contract

r17_catalogue_page(path,page_index,&result) expects a separately validated read-only FAT32 provider. Six entries per page, <=4 safe 8.3 path components (max 63 characters), visible directories and nonempty .GB/.GBC entries. Long filenames are aliases only, unsupported visible aliases fail closed. No recursion, heap, sector-sized buffer or file payload reads. Entire bounded directory scanned before page becomes valid. Error, not-ready, range, limit or sticky IO/epoch fault clears all staged results. Fingerprint diagnostic only, not a cryptographic identity. Page scan capped at 256 PFF-returned entries. Synthetic provider caps partial reads at 512; future real provider must independently verify geometry, media identity, chain bounds and deadlines; PFF may treat malformed FAT chains as EOF. No speculative hardware registers.

## Limits and actual results

Host and real Game Boy binary run same C tests. Verified root, nested fragmented GB folder, nested child, 12-entry GBC paging six at a time, exact names/sizes, path rejection, invalid page, offline provider, late IO failure, identity drift, bounded malformed cycle. Tests execute on both SameBoy DMG and CGB compatibility models; receipt is internal WRAM D000-D013. Evidence files test-results.txt and sameboy-receipt.json show actual host and emulator results. No observed cart-space or serial-register writes in tested execution. This is software fixture evidence only, not proof on physical Kaico. No firmware changes, SD access, real directory extraction, ROM launch or wireless transfers yet. Live hardware integration requires an exact-identity qualified cartridge access mechanism and permissible read-only hardware testing.

Native structures: 119 B page, 42 B FATFS, 16 B DIR, 22 B FILINFO; linked static WRAM 196 B excluding 20 B receipt and startup/stack work. This is not all-future-stack memory proof, nor includes the future provider or UI. All runtime test results recorded in evidence; no invented physical results.
