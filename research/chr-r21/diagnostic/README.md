# CHR-R21 — Native read gate and catalogue integration (fixture only)

28 December 2026. This does not bind the physical Kaico controller, create a deployable GBOS, execute vendor ROM code, read a physical SD card, flash, or change saves. This is a bounded integration of previously qualified original/open-source components, not another device driver. Live SD remains unbound.

## Why this integration is new

R20 established the synthetic handoff, read-only fixture catalogue and host transport verification as separate qualified pieces. R21 establishes the diagnostic boundary the real read-only adapter must later satisfy: do not expose even fixture catalogue rows until a known metadata sector has been read twice by the existing R19 provider, both full blocks compare, reference CRC and complete bytes match a separately encoded reference, and the nominal capacity and identity remain pinned across the probe-to-mount transition.

The existing R19 transport has only compile-time fixture attachment; the new code refuses non-fixture compilation. Live/unbound selector never calls transport. The gate uses R19's ordinary paired read and R17's unchanged Petit FatFs page parser. R21 selector reuses exact Pocket Milo-derived R19 screen tile art/helper functions. It calls the original browser only after gate success. Each new page, directory or retry repeats the gate; cursor-only/metadata detail changes reuse the existing validated snapshot and do not access data sectors. The detached provider is not a live session token after the snapshot is returned. Each new listing reattaches and repins.

Synthetic reference: R16 generated logical MBR LBA0, 512 bytes, cap 69280, identity 1, CRC32 D14828F1, SHA-256 402347e478dd035051a0af0a2b7cc50fccac5f69a2f58d3f9bbd94eb5f994179. Native fixture uses R17 compressed sectors; full reference bytes generated separately from the pinned R16 fixture source. **The two representations originate from the same synthetic dataset, not two physical independent card readings.** The reference checksum is diagnostic (not cryptographic identity), and complete bytes also compare.

## Actual results

- Host C gate with ASan and UBSan: 78 assertions, zero sanitizer reports. Leak detector disabled because ptrace in executor prevents it; no heap allocation in gate. Positive root returns four synthetic rows from R17, with 2 probe-sector callbacks + 34 catalogue callbacks. Nine native page-loading requests (initial root plus eight changes) each requalify probe. Host tests nested listing and GBC pagination.
- Negative cases: unbound/no backend (0/0 reads), out-of-range test selector (host), distinct paired data (2/0), same-but-wrong paired data (2/0, CRC 7C450343), read refusal (2/0), changed identity after accepted probe before opening catalogue (2/0), third read refusal in ensuing catalogue (2/3). All return no visible rows, clear output and detach; retry remains blocked. These are injected synthetic failures, not physical timeouts.
- Native SameBoy v1.0.5 revision ea667ad79aa28409f034b1fd6da7304e1844750d: DMG and CGB compatibility modes 217 assertions each, 1,694 frames each, 0 cartridge CPU writes and 0 serial register writes. Dirty 8192-byte WRAM on 08E5 handoff, 2216 linked DATA bytes cleared, initializer/observers correct. Zero post-handoff retained-prefix execution. No write/ROM-payload read symbols linked.
- Synthetic composed input exists only in interpreter memory. Its hash 1f95731e44f0ba51dad6a8c448d846e879068be77e20b676be392f1195c3c551 is an evidence identifier, not a user ROM. No linked .gb retained.
- Atlas in evidence/R21-sameboy-atlas.png, actual CGB compatibility-mode screenshots with 3x nearest-neighbour scaling, 737965973c80d34bddb25008b1bff8c7771c4622a87863f8c811553f212f4c2e. R19 title on successful listing intentionally unchanged; R21 header on selector/failure. Screenshots only contain synthetic GB/GBC names.

## Replay

Pinned R16 original fixture generator, R17 native source/generated fixture, R19 provider/menu, R20 overlay composer/harness, GBDK 4.4.0, SameBoy. Build source and fixture as documented in previous branches first. Then:

```sh
./run.sh /path/gbdk /path/libsameboy.so /path/r19/menu /path/r17/native /path/r19/paired-provider /path/r16/fs /path/r20/native
```

Requires GCC, Python 3, Pillow. `adapt_harness.py` derives the actual native test from exact pinned R20 harness rather than duplicating emulator plumbing, using original overlay composer. The generated script, host test executable and transient linker .gb are removed on exit. No executable deployment package. `dependency-sha256.txt` gives exact locally used dependency hashes; `run.sh` verifies versions before execution. Actual test receipts: `host_receipt.txt`, `reference_receipt.txt`, `native_receipt.txt`, `evidence/gate-native-receipt.json`.

## Unresolved and explicit gate to hardware

- This does not identify or call the cart ABI, nor execute existing vendor read routines; no native cartridge provider is present.
- R21 nominal synthetic identity cannot establish physical card identity or freshness. It deliberately hard-codes one fixture geometry/reference, not a generic physical media qualification. R19 physical deadlines, transport CRC, cleanup and exact geometry/mirror/metadata-allowlist prerequisites must be met; this gate does not replace them. All existing R20 limitations remain.
- A future permitted physical read-only adapter would need approved immutable exact hardware/firmware provenance, bounded read and cleanup semantics (including implicit writes), independently acquired card identity/geometry/reference, no save/flash/loader persistence side effects, and recovery qualification before any live run. No physical installation or writes are requested here.
