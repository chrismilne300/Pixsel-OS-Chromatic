# CHR-R30 integrated native catalogue checkpoint — 28 December 2026

Base: R29 6b374239ff0adfa13dac529b19c81c58d7f67e27. GBDK archive SHA256 8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad. SameBoy ea667ad79aa28409f034b1fd6da7304e1844750d, library SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c.

R19 Pocket Milo-derived UI, R17 Petit FAT catalogue, R27 geometry, R28 fixed-root chain guard and R29 native driver gate are integrated with synthetic FAT32 media in an emulator-only overlay. The automatic root discovery in sibling discovery/ is independently qualified only, not merged into this build. No vendor bytes are contained in the sealed fixture.

Results: 56 assertions each DMG-B and CGB-E, 1544/1542 frames, 530 reads and 111 closes per model, 21,164 simulated cartridge writes intercepted per model, zero effective cartridge or serial writes. Final sealed fixture SHA256 a36c45ec35528dd0690f4592adf2ef1cbf386964eb2321d2e565046ac9ae879e. 16 assertions per model each for negative synthetic command and no-overlay default, no rows, no writes. Independent RAM layout and directory discovery evidence in sibling directories. No real SD access, device writes, flashing or live saves. Physical entry/init/return path, persistence and register decoding remain unqualified; see entry/ENTRY_RESEARCH.md. Do not deploy the fixture.

## Reproduction
Verify source pins in integration/SOURCE_PINS.sha256. Stage r19/* from dev/chr-r19 research/chr-r19/menu; r15/* from dev/chr-r15 research/chr-r15/milo; r28-geo/* from d3190f56c5c0c81ed492ea83ffdfa7250b368850 research/chr-r28/geometry; r27-geo/* and r27-native/* from same revision research/chr-r27/geometry and research/chr-r27/native; r20/metadata.py from dev/chr-r20 research/chr-r20/metadata/metadata.py; r26-cat/fixture.py from df07e6305412bfe3cc677074eadd71f47de80da2 research/chr-r26/catalogue/fixture.py; r26-cat/chr-r17/native/src/* from ca4891b99f5dafc2899c030d57fd0168d9288993 research/chr-r17/native/src; r26-cat/chr-r16/fs/{README.md,r16_catalogue.py} from dev/chr-r16 research/chr-r16/fs; diagnostics/*.py from 79a4550f0d59f6555dbc46ce1830734347dc3738 top-level diagnostics; r26-cat/chr-r16/fs/upstream/txt/* from RodrigoCard/TXTReaderGB b473b93aa8e83988a23dc35e83aa2093d51cf00b top-level paths. Stage R29 lifecycle and dependencies under /tmp/r29-build from base revision using exact private owner capture (not distributed). Extract GBDK to /tmp/r30-toolchain/gbdk.
```
python r26-cat/chr-r17/native/src/prepare_fixture.py "$PWD/r26-cat/chr-r16/fs"
python r28-geo/generate_guard_fixture.py "$PWD/r26-cat" "$PWD/r27-native" "$PWD/r20" "$PWD/fixture"
python r19/prepare_assets.py "$PWD/r15" "$PWD/fixture/native_assets.h"
bash build.sh
python test_integrated.py '<private capture>' '<SameBoy.so>'
python test_integrated.py '<private capture>' '<SameBoy.so>' --negative
python test_no_overlay.py '<private capture>' '<SameBoy.so>' --negative
```
Next: integrate separately qualified automatic directory discovery, verify new map and negative cases, resolve actual Kaico entry before permitting any physical access. First actual target is bounded read of known boot metadata, compared with independent SD reader evidence, no file transfer. No physical installation approved.