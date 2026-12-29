# CHR-R44 — exact stock Kaico overlay loader, transport and activation replay

## Scope

This is a new **callback-only native CPU test**, not a cartridge test or a firmware candidate. It reuses the owner's existing capture and the same Pocket Milo SameBoy binary recovered in R43. No physical device opened. No cartridge effect forwarded. No ROM output, patched ROM or owner binary redistributed. Do not install a replacement overlay based on this test.

## Source pins and reuse

- Owner Flashmaster Pro.gb (GB Operator integrity-warning capture, not full/factory authenticated), length 32768, SHA256 `2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd`.
- Pocket Milo existing SameBoy binary SHA256 `55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d` as R43; binary is not distributed.
- Reuse R29 native transport (prior exact capture addresses 0F54, 1283, 0430, 1401), R37 overlay restore (0267 -> 029A -> 4B34), and R43 entry replay harness. Previous checkpoint R43 commit `6cfa78a59143ca1f905ff535fc6bb2e1e23504ab`.
- The existing source adapter was NOT rewritten or flashed; this executes unmodified captured CPU bytes across a new combined path. The initial file-open lookup at 2664 is intercepted; the fixture seeds file count, cluster geometry and first sector only. No native FAT mount, open routine, file-size rounding, CPLD decoder or actual SPI card timings are inferred.
- Selected model cluster size 128 sectors (a single contiguous run with no FAT-next-cluster transition during 64 sectors); user's prior 8 GB card used 8 sectors per cluster, so **not a replay of the user's exact volume geometry**. The fixture is deliberately narrow and does not qualify fragmented overlay loading.

## Results (16/16 cases; 1,811,418 actual emulator instruction steps)

Both DMG-B (model 2) and CGB-E (517) pass identical outcomes. CPU enters captured stock overlay controller at 4C4C. Capture invokes existing-file open with mode zero and literal /EDGB/GBOS    GB. Mock open outcome sets the existing captured high-layer state for an offline fixture. The exact captured controller's 23A5 high layer executes, invokes actual captured 1283 transport and 0430 staging read, and success flows through captured 0267 overlay activation. In the positive case a single captured read command serves eight 8-sector chunks. Actual code branches are constrained to an explicit fixture allowlist; flash program path (1342) is excluded. All modeled data bytes are synthetic deterministic values and stay private to the process. Stop before executing the staged overlay's replacement menu region at 4B34.

Per model:

| Fixture | Result | Staged bytes | Restored bytes (payload + marker) | Terminal logical cursor (fixture LBA) |
|---|---|---:|---:|---|
| 64 sectors | Activation stop | 32768 | 30721 | base+64 |
| No overlay (F0) | 00 return | 0 | 0 | inactive |
| Open error (D3) | D3 return | 0 | 0 | inactive |
| Short (63 sectors) | F3 return | 28672 | 0 | base+56 |
| Short (7 sectors) | F3 return | 0 | 0 | inactive |
| Command error | D2 return | 0 | 0 | inactive |
| Excess (65 sectors) | Activation stop; 1 sector left | 32768 | 30721 | base+64 |
| Data-token timeout after 20 sectors | D3 return | 10240 | 0 | base+24 |

Successful 64-sector case counts **63,596 blocked external store attempts**: 32,768 staging aperture stores, 30,721 overlay restore/marker stores, 95 selector stores, 9 command-data stores, 3 shadow-address stores. The first 2 KiB is staged but not restored; the restored payload is precisely byte 2048 onwards. This proves a logical copying path in this particular capture, **not** that these locations are physically safe SRAM. 0 effective physical writes in every test. Positive staging SHA256 `25ef7c845a9d24a0f5bdcd43ab532aa2750b04bc03fa9b7595261d87c1bcf123`, restored payload SHA256 `5233189c7228b4c6db5529fae972a84c2c8eb7ff33f7b5caef8deccdc5828809`.

The fixture supplies CRC16 bytes FF FF after every sector. Independent CRC16 check (initial zero, polynomial per Python crc_hqx) shows 64/64 deliberately wrong CRCs; the captured software accepts the modeled bytes anyway. Whether underlying CPLD/card validates CRC itself is **unknown**. This is an explicit integrity qualification gap for the captured software path, not an accusation about all hardware. The 65-sector test also shows no exact-sector-count gate at this high layer. Error on a short file occurs **after** 28 KiB staged, and a token error leaves 10 KiB staged plus a cursor advanced by 24 sectors despite only 20 sectors arriving. Thus this stock overlay load is not an atomic, read-only or safe diagnostics entry. A failed overlay test on hardware could affect unknown cartridge storage even when activation is never reached. No firmware or save changes performed.

## Physical decision

Do not invoke stock OS loading with a custom GBOS file. Do not infer SDRAM/SRAM bank mapping from emulator. The stock read path is a promising source of exact controller software, but safe live use still needs independent recovery, physical mapper decode and consent specifically covering controller-register stores in an identified non-NOR/non-save mode. Existing user prohibition on physical device writes remains a hard stop. Next hardware experiment should be passive observation of stock-mode SD access by approved suitable means; use known reference sector from the owner's backed-up, sacrificial card and corroborate independent content. No actual unit is connected to this workspace.

## Reproduction

```sh
python overlay_replay.py /path/to/owner_capture.gb /path/to/pinned/libsameboy.so > receipt.raw
python - <<'PY'
import json
from pathlib import Path
v=json.JSONDecoder().raw_decode(Path('receipt.raw').read_text())[0]
assert v['cases']==16 and sum(r['executed_steps'] for r in v['results'])==1811418
Path('receipt.json').write_text(json.dumps(v,indent=2)+'\n')
PY
```

The known SameBoy trailing status banner is omitted from JSON receipt. No test binaries or private material are published.
