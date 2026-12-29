# CHR-R43 — exact owner capture recovery and stock Load Only execution gate

## Recovered inputs, not redistributed

The user's project Library still contains the original supplied capture and generated C conversion. Read-only materialization rechecked SHA-256:
- Owner "Flashmaster Pro.gb", 32768 bytes, `2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd`. This is the GB Operator integrity-warning capture, not authenticated full NOR/BIOS recovery.
- Owner "Flashmaster pro.c", 995249 bytes, `160e462d932694ca7d3ac2677790e2f59f5e850165adf5c642ea8c7027e53ca0`. A generated gbrecomp translation unit references missing project header. It is not a standalone rebuildable or safe Kaico source package.
- The owner's "Kaico-GB-GBC-Flash-Cart-Firmware(1).zip" SHA-256 is `c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455`; embedded EDGB/GBOS.GB (32768 bytes) is `a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae`. Exactly matches R35's already rejected nonmatching archive; the archive contains other files not accessed beyond the listing and setup note. No ZIP or ROM was executed or copied to a physical card.
- Recovered Pocket Milo emulator binary SHA-256 `55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d`. Reused as already built from the sibling project; no exact upstream commit provenance inferred from its binary or folder label. The R37 previously pinned binary is distinct and was unavailable in this runtime.
- Existing CHR-R37 entry replay Git blob `c75b9f4f7737b8c82fdee79c05d18dad9c4d7073`; copy here changes only the SameBoy binary hash pin, preserving native CPU and callback model. Earlier receipt Git blob `f3beb02a998f4bdf9084f7ebc227d5c815579d80`.

## New qualification: file menu's Load Only is not a cooperative SD mode entry

The captured file menu dispatcher starts at 0x505D. Its table distinguishes "Load And Start" (index zero), "Load Only" (index one), and cancel. Each accepted selection calls the **same captured file-loading function 0x5111**. Only index zero, *after successful load*, calls game-handoff routine 0x54F9. Index one returns to the stock menu; it does not retain execution of the selected .gb in SD mode. Partial/failing load must not be treated as success.

The shared loader displays its warning, obtains a file record, opens the selected file, derives erase extent based on file sector count, and then calls the stock erase entry at 0x5281. The original owner capture maps the erase vector to the erase routine and thereafter uses the program-transfer branch of 0x23A5; the read-only path used by the stock overlay is a *different* branch. This is classification of existing ROM behavior, NOT instructions for performing such operations. Neither Load Only nor Load And Start qualifies as a no-write test under the project constraint. No actual erase/program command executed here.

`load_only_gate.py` runs exact capture instructions on SameBoy models DMG-B (2) and CGB-E (517). It intercepts GUI decisions and small stock helper calls, supplies a synthetic nonempty 32 KiB file sector count, and halts before first erase entry or game-handoff entry. In the separate dispatch matrix the loader call is intercepted to test success and D3 failure transitions; in the loader-prefix matrix the menu choice and other lower helpers are intercepted, with actual CPU instructions executing the load prefix. Cancel skips the loader. Early read and open failure each return D3 before reaching erase. It allows only WRAM writes and rejects any cartridge-window or unexpected read; none were attempted.

Results: **22/22** test cases, 3,934 actual emulator instruction steps. 16 returned, four reached the erase-entry stop, two reached handoff-entry stop. Zero external stores attempted in the executed slices. This does not establish no stores in the *rest* of the stock load sequence: execution is deliberately halted before its destructive part. `load_only_receipt.json` records all cases.

## Fresh repeat of R37 on recovered CPU source

`entry_replay_new_lib.py` executes the exact previously recovered owner capture across all four mode-entry scenarios, both model variants, using the newly recovered already built emulator binary; **8/8** cases, 642,866 emulator steps. Every result field exactly equals R37's previously published receipt results (including 32 KiB cold mirroring, 30 KiB modeled overlay and normal-game configuration handoff), despite the different emulator hash. The modeled cartridge decode remains explicitly synthetic and all cartridge effects are suppressed. No physical reads or writes. `entry_replay_receipt.json` contains parsed emulator JSON; the known final non-JSON emulator banner "Program is running, use 'interrupt' to stop execution." was omitted. This is a repeat with real captured CPU instructions, not a new proof of CPLD decode.

## Next safe route

The owner archive is not an independently authenticated original revision, normal launch changes mapper state, and stock Load Only is a programming path even without starting the ROM. Thus no known safe way for a normal Pixsel .gb to access the Kaico controller just by using the menu. Do not deploy an overlay or invoke any unknown cart registers. Read-only operation in physical OS mode still requires vendor-documented mode/entry/exit plus independent recovery, or non-invasive passive stock transaction observation proving decoder semantics. None is newly established.

The user previously confirmed Chromatic camera interface VID/PID 374E:0101 MI00 and the stock Kaico screen already lists actual filenames. A camera stream catalogue fallback can potentially report *visible names only* from user-controlled stock menu navigation without new firmware; future qualification must establish fresh live frames and OCR accuracy, and must label output as visual-only, not SD sector or ROM file readback. It cannot prove file content, hidden directories or ROM integrity. This track is optional and separate from direct transport qualification.

## Reproduce

Requires user-supplied exact capture and exact emulator (we do not redistribute either); no device attached. From this directory:

```sh
python load_only_gate.py "/path/to/Flashmaster Pro.gb" /path/to/libsameboy.so
python entry_replay_new_lib.py "/path/to/Flashmaster Pro.gb" /path/to/libsameboy.so
```

Original CHR-R37 entry script source in `research/chr-r37/entry/replay.py`. Previous R35 mode/recovery documentation in `research/chr-r35/{README,mapper,recovery}.md`. No executable ROM or physical device probe output from R43.
