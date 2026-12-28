# CHR-R27 — native catalogue and recovered Kaico SD caller composition
2026-12-28 | base R26 df07e6305412bfe3cc677074eadd71f47de80da2.
Research fixture only. No physical device I/O or firmware export.

## Qualified
- Recovered exactly R17 catalogue source and Petit FatFs, R26 fixture generator and R25 transport from pinned previous revisions. GBDK 4.4.0 verified archive SHA256 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad. No vendor binary is published.
- Native direct fixture: 26 assertions, 23 pages; malformed cyclic FAT stops at 1024 raw reads / 512 pairs and no partial page. Native test execution on DMG-B model 2.
- Full native catalogue + actual R25 CPU assembly through explicit emulator overlay: DMG-B (2), CGB-E (517), each 25 assertions / 22 pages / 756 raw sector calls / 374 verified pairs. 1,512 CPU sector transactions total. Each run 17,921,536 CPU steps (runner's instruction iterations), min initialized SP DEEF. Identical page results and full transport records across models. Independently examined raw CGB receipt against R26 host outputs, and full CPU payload digest and packet records against fixture. Direct and CGB raw audits each reject four deliberately altered receipts.
- Original root, nested GB/GB-NESTED, GBC page 0/1, MBR root and changed names/size validated. Faults: late command TX/RX and token timeout, corrupt payload; page zeroed, subsequent requests blocked, new synthetic session succeeds.
- Each transport run blocked 16,613 software cartridge write attempts (not zero attempts); zero effective writes and no physical access. All driver transactions returned with balanced stack.
- Separate strict R06 FAT32 geometry policy C port: 301 host differential vectors, 51 sanitizer-enabled host vectors, 51 native vectors per DMG-B and CGB-E, no failures. Not yet integrated into catalogue and not a chain/mirror validation substitute.

## Reproduction
Read native/README.md, transport/README.md, geometry/README.md, safety/README.md. Exact input source pins and raw receipts included. Source from R26 and earlier remains immutable. Recreate the local build using the documented owner archive and pinned emulator; do not export or physically execute these tester images. The native parser/adapter is compiled into a normal fixture ROM for emulator execution; owner routine bytes exist only in an emulator callback overlay. Compressed transaction logs in transport/ decode using base64 -d | gzip -dc. The independent-audit scripts compare both models with the generated fixture and the R26 summary; verify_native.py requires header+record bytes extracted from SameBoy (direct-final.raw or native_cgb.raw).

## Remaining blocker
All reads are synthetic, with a fresh isolated backend per raw transaction even though CPU and native parser execution are continuous. No physical card entry mode, memory mapping, SD initialization/stop, electrical CRC or real sector provenance is proven. GBDK shadow OAM occupies C000-C09F and overlaps driver cursor and fixture selectors; safe in displayless DI test, not accepted with graphical UI. Actual data C100-C3C5, 710 bytes; sector C11E-C31D; code 1200-50AE and HOME 50AF-52AA. Diagnostic receipts reserved D000-DB9F. This layout is not a qualified Kaico override or storage plan. Keep stock firmware, saves, cart compatibility and all prior source intact.

## Next work R28
Qualify an explicit continuous synthetic transport stop/restart/cleanup lifecycle without cursor-only resets. Resolve shadow OAM memory ownership and real-time integration with recovered Pocket Milo menu; integrate strict geometry and existing metadata-chain planner after their boundaries are established. Continue first-known-sector hardware gate research and obtain installed hardware mapping/identity evidence. Do not flash, load a GBOS override, expose the hardware reader, or transfer ROMs yet. No unsupported claims of live access.
