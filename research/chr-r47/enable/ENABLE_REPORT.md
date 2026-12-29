# CHR-R47 — exact stock SD-controller enable and initialization to one-sector read

Offline only. Owner 32768-byte GB Operator integrity-warning capture SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd, not authenticated stock recovery. Every cartridge-space store blocked; no hardware access, ROM output, firmware or save modifications. Synthetic wire model, not electrical decoding.

Base commit 7564294b44b74b950ea6af5bc7cb1ed51452a553; reuse exact research/chr-r45/sector_replay.py Git blob a326c17926b8596c017810314d9b15d97a2b4b15, only emulator hash replaced in memory. R37 disassembler Git blob 3eb871f70e0e87a61abd2203bdb6ab49a0933f18. SameBoy 1.0.5 sibling R47 rebuilt core from Pocket Milo UI08E nested source archive SHA256 acf9b3438f656090af1157b827a7812d90d16f4a1afbe38382f15308563289aa; lib SHA256 b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245.

## Stock entry and capture semantics
Existing menu 4B34 -> 4B78. At 4B79 calls vector 0216 -> JP 03A0. This helper's three logical stores were verified in native CPU replay, starting shadow 7F, ending 02:

| Instruction | Observed logical store |
|---|---|
| 03A2 | BF00=02 |
| 03A7 | BF80=02 |
| 03AA | 0213=02 |

Callback PC is following instruction (03A5, 03AA, 03AD). These are observed logical selectors/config/shadow, not physical safe mapping. 0213 is logical ROM-space not qualified WRAM. Stock menu executes UI helpers then 4BAD calls disk init 1017, exits on nonzero E, and at 4BC6 calls FAT mount 1505 if successful. Harness calls the two stock entries separately (does not run full menu boot or FAT mount).

1017 clears C129 and 0203, calls 0225 -> 03CE (shadow bit1 OR 2), then 1401 stop (inactive all-FF cursor C125..C128 skips CMD12; otherwise issues stop and invalidates cursor regardless returned status). 1029 generates 32 FF exchange calls to 021F/03AE; 03F5 polls BF00 bit6 with no timeout. 103F calls reset helper 14BA argument 1; up to two CMD0 attempts expect reply 01, C0 otherwise. 1052 CMD8 argument 000001AA (0DBB command, 0D61 CRC7 routine); five subsequent FF exchanges; FF gives C1, 05 legacy branch, otherwise sets flag 0203 bit1 (no actual R7 echo check). 109E SD-v2 branch CMD55 argument 0000FFFF, ACMD41 argument 40300000, bounded outer polling, CMD58 argument 0. 112C makes four FF exchanges and OCR first-byte bit6 sets flag bit0 (block addressing). CMD58 reply only checked against FF, not zero, with no explicit OCR bit7 busy check. 1161 legacy branch CMD55/ACMD41 arg zero, optional CMD1 polling. 122F invokes 0228 -> 03DE (shadow bit0), sets cursor=1, C129=1, E=00. End shadow 01 SD-v2 vs 03 legacy before initial read; flag 0203 03 (SDHC), 02 (SDSC) or 00 (legacy). 1283 compares LBA to cursor, starts CMD12 and CMD18 if unequal, scales by 512 if flags bit0 clear via 1246, calls 022B -> 0430 copy. R37/R43 still show ordinary game launch changes mapper mode, Load Only enters programming path, and R44 overlay has unqualified writes. Not an executable physical probe.

## Native results
32/32 cases, 16 per DMG-B and CGB-E identical excluding model ID. 1,196,076 instrumented core run calls excluding synthetic boot. Independent standard CRC7 recomputation checked each 0DBB command packet, FF CRC for 0F54 separate fast command. All external stores blocked (including 131 SDHC init; SDHC init then LBA0/7 total 171 attempted). No ROM exported.

| Per CPU scenario | Status | Core calls | Result |
|---|---|---:|---|
| SDHC init | 00 | 8634 | flags=3, shadow=1, cursor=1, mode=1 |
| SDSC init | 00 | 8629 | flags=2, shadow=1, cursor=1, mode=1 |
| Legacy SD | 00 | 9924 | flags=0, shadow=3 |
| Legacy CMD1 branch | 00 | 8450 | flags=0, shadow=3 |
| CMD0 response 00 twice | C0 | 3859 | rejected |
| CMD8 response all FF | C1 | 73670 | rejected |
| CMD58 R1=01 | 00 | 8634 | invalid modeled status accepted |
| Stale cursor initially FFFFFF00, CMD12 all FF | 00 | 68551 | failed stop ignored, init continues |
| BF00 ready stuck clear | none | 1586 | external cap 512 polls, PC=03F8, unbounded native loop |
| SDHC / initial LBA0 | 00 | 11279 | 512 bytes exact |
| SDSC / initial LBA0 | 00 | 11367 | 512 bytes exact |
| Legacy SD / initial LBA0 | 00 | 12662 | 512 bytes exact |
| Legacy CMD1 / initial LBA0 | 00 | 11188 | 512 bytes exact |
| SDHC / initial LBA7 | 00 | 11279 | 512 bytes exact, CMD18 arg 7 |
| SDSC / initial LBA7 | 00 | 11367 | 512 bytes exact, CMD18 arg 0E00 |
| SDHC / initial LBA1 | D3 | 336959 | zero bytes, cursor=2, no CMD18 |

12 successful initial one-sector calls across both models run immediately after proven synthetic stock init on same emulator, without reseeding flags/mode/cursor. Only subroutine arguments and call registers set. Initial cursor=1 causes CMD12 then CMD18 at first LBA0/7; all 512 bytes, sequential WRAM write locations and guards verified exactly. One CRC byte remains outstanding at return. Newly verified initial-LBA1 hazard: bypasses CMD12 and CMD18 because cursor=1 after initialization despite no stream begun in model. Token timeout then cursor advances to 2 and zero data copied. Do not consider that a valid read or retry from this state. Next physical/useful diagnostic must start with LBA0. No unqualified capacitor/mapper register commands on real hardware.

Synthetic responses purposely narrow, not full SD initialization validity: dummy CMD8 extension all FF and OCR first byte 40 (SDHC) or 00 (SDSC), busy bit7 clear. Stock code accepts despite these model values. CMD58 nonzero R1, stale stop timeout, unbounded ready loop are new qualification gaps. Actual card response/timing and hidden controller CRC remain unknown.

## Reproduce
This is offline only. Use locally supplied exact owner capture and pinned rebuilt core, and fetch exact base R45 source. Script verifies hashes. Parse first JSON object (SameBoy may append debugger banner). Compare each model pair omitting model ID.

```sh
python init_replay.py "/path/to/Flashmaster Pro.gb" /path/to/libsameboy.so /path/to/chr-r45/sector_replay.py > init_chain_receipt.raw
```

`init_chain_receipt.json` contains 32 executed cases, exact model agreement and 1,196,076 core calls. Source and receipts not containing owner ROM bytes may be published; never distribute ROM itself.

Physical stop gate: authentic stock recovery, non-NOR/non-save selector decode, safe entry/re-entry, true aperture/CRC and bounded cleanup, then independently acquired actual reference sector. Controller writes require specifically qualified volatile decode and authorization. No hardware writes performed.
