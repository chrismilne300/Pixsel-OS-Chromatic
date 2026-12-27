# CHR-R17P — Kaico boot residue preflight (27 December 2026)

**Ready for review:** ordinary 32 KiB Game Boy diagnostic; no SD reader. This does not list ROMs, establish hardware identity, or qualify the SD peripheral as visible. No hardware test or physical writes carried out. Release SHA-256:
`dd12819789e52cca93a28b84809e64c35c6e4c1c05daef3f9d0f0230c2580674`.

## Why this is a useful next test

The exact owner-provided archived vendor OS (not a readback of installed firmware) has a normal-game launch path 5324→0240→05A7. R16 found the loader copies 256 bytes from ROM 05C6..06C5 to internal work RAM C000..C0FF through 0785 then jumps there. The relocated terminal stub changes mapping/configuration and jumps to ordinary ROM entry 0100. A normal GB program can fingerprint this volatile RAM before overwriting it. A full+prefix CRC match is evidence consistent with residue of this exact vendor reference, not proof of boot mode, CPLD hardware, or access to an SD peripheral; CRC is not cryptographic identification. A nonmatch is inconclusive because the cart could be using a different OS (SD GBOS.GB absent), loader, or boot path, and reset may erase RAM. Neither outcome authorizes cartridge register access.

Owner archive 25,753 B SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; EDGB/GBOS.GB 32,768 B SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Reference region SHA256 d70c57fd54537d9971f20d1c3ae99a6d7af03566a28d53623891c85ce0f5d1a4. First16 SHA256 333bff285582e6e8566aa11952d7c28d85a3735ad518f51c644fd3bf7a068f8f. Only expected CRC32 values EE9F73DB and 3DE6E51B are in the diagnostic, not code/data from the owner archive. No vendor instructions run in testing.

## Implementation

The ROM header is the same mapper-0 ROM-only format as qualified R15/A21. Header jumps to 0150 without changing register values; first instruction DI then captures A/H/L/D/E/C/B into C100..C106 before changing stack or reading C000..C0FF. Exact uninterrupted snapshot CRC32 uses reflected ISO polynomial 0xEDB88320, all-ones initial state, final complement. C110..C113: CRC first 16 bytes (little-endian), C114..C117 entire 256 (little-endian); C118 flag one only if both expected CRCs match. Rendering begins only after snapshot and uses the native Pocket Milo tile set, ordinary LCD/VRAM/WRAM/interrupt registers. HL, DE, and C at entry are shown simply as observations; no mode values interpreted. No cartridge-window operations, serial commands, or SD writes. LCD on final status, infinite idle loop. Power off normally to exit; do not replace or rename vendor GBOS.

Reuse exact prior source and assets:
- A21 assembler/header helper from CHR-R12 commit 5a0c72477563be1bc36e3b2760f0003023e5c397; source hash 1405607392d9a7e375ca1182b27fa8ace175e2fe3d376c2e0304a86030b032c1.
- Original Pocket Milo UI07Y archive SHA256 951a8684e5070cdf6a53d877436c79cc82ae94f3827d1e136e8327d104c31975; extracted 96 original A0..FF 1536-byte tiles SHA256 4da1f1b32b31b7b4adc69135705a9ccd8f36828d8e0805b22f728daeaa7bb31c. R15 graphics system reuses exact original tiles and normal/inverse palettes.
- R16 static path provenance documented in CHR-R16_KAICO_SD_PROTOCOL.md; pinned gbdev/gb-opcodes@376f61c86fdac2048f7ce5fe838ae756b306017e.

## Offline reproduction and genuine tests

```sh
python build_pxr17p.py
python test_pxr17p.py /path/to/pinned/libsameboy.so PXR17P.gb /path/to/owner.zip
```
Python 3 and PIL for screenshot harness. SameBoy upstream @ ea667ad79aa28409f034b1fd6da7304e1844750d v1.0.5, lib SHA256 dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879. Host injects fixture bytes as data at C000..C0FF before CPU begins, with separately original tiny compatibility bootstrap, not vendor OS. Bootstrap sets representative HL=06C6 DE=C000 and C=42; these are synthetic, not claimed physical observations. All six combinations DMG/CGB compatibility × three fixtures tested against host zlib: exact match, arbitrary sequence, and same prefix with one mutated later byte.

| Injected fixture | Full CRC | First 16 CRC | Correct result |
| --- | --- | --- | --- |
| archived residue | EE9F73DB | 3DE6E51B | CRC MATCH / NOT A DEVICE ID |
| unrelated bytes | 29058C73 | CECEE288 | CRC DIFFERENT / INCONCLUSIVE |
| prefix collision only | EEE883D6 | 3DE6E51B | CRC DIFFERENT / INCONCLUSIVE |

All six tests PASS. Each 24-frame run observed CPU memory writes via SameBoy callback, including bootstrap: 4,837 DMG / 4,852 CGB compat; zero cart-space writes, zero serial FF01/FF02 writes, zero C000..C0FF writes. Snapshot bytes unchanged by runtime. Actual PNG captures in evidence. Full per-address traces and test receipt produced offline; no device trace. ROM header and checksums pass independent root audit. Hardware cart's own normal launch path can modify SD/flash independently of our ROM, so physical execution is a separate decision; not zero physical write guarantee.

## Independent corroboration and limitations

Official Kaico product and download pages establish stock flashcart use and vendor support but no public post-handoff SD ABI or supported companion identified:
- https://www.kaicolabs.com/pages/downloads
- https://bitwise.bperki.com/2026/03/06/fixing-an-everdrive-clone-part-2/ — 2026 independent older-EDGB-clone repair investigation reports measured flash write gating and shared controller mode registers that affect NOR programming. Different, unspecified PCB from exact Kaico; caution, not interchangeable API or authorization.
- https://bitwise.bperki.com/2026/03/06/fixing-an-everdrive-clone-part-3/ — related destructive repair method, not an applicable safe test.

R16 found data/status/control ports in vendor established OS mode, but their read and write effects and decoding after mapping handoff are unresolved. No passive cartridge probe or ordinary-game SD driver qualified. Earliest physical evidence is a user-approved conventional boot of this ordinary diagnostic on a backed-up spare card, recording the screen; it does not prove SD access. No commands are sent to cartridge or serial by this ROM. If no physical writes are permitted at all, stop here rather than copying/running the ROM; ordinary flashcart loading itself may write flash and saves. To advance, obtain an independently verified exact controller ABI or qualified stock startup/read-only bus trace using supported non-invasive equipment. Do not try guesswork based on clones or install replacement GBOS.

