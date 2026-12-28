# R29 actual-capture native read transport research — NOT a deployable ROM
This independently executes selected exact owner capture routines through SameBoy callback overlay. It never runs the original image at startup, the user C export, physical device API or writes to the actual cartridge/firmware/SD. Do not package this as a physical test. No ROM is emitted. The owner image is unverified (Playback integrity warning) and not included. Real entry mode, SD hardware ready/busy semantics, CRC, initialization and physical recovery remain unqualified. Native test seeds only a modeled SDHC flag/initial inactive cursor, not a live controller. Model writes to 0213/BE00/BF00/BF80 are intercepted and counted, zero effective cartridge writes.
## Source inputs
Owner capture SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd. SameBoy library SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. Use same pinned Pocket Milo core build as R28. This run does not need GBDK.
Stage exact prior source from the dedicated project's:
- dev/chr-r23 research/chr-r23/storage/compact_replay.py -> chr-r23/compact_replay.py (SHA256 3049a106f95055889dca108d113480c88f0d00611e60c507eb5833f07a7d1d3b)
- dev/chr-r24 research/chr-r24/sd/full_command_replay.py -> chr-r24/full_command_replay.py (SHA256 496ba523354e87e1ffefe01438e831a616ab1f775ba32411de362aa455856f1d)
- dev/chr-r25 research/chr-r25/fast/fast_command_replay.py -> r25/fast/fast_command_replay.py (SHA256 0df04c7cc4a6ea65bc900022e182e37c662b2abbac709f72f878086711ec2ced)
Use exact pin checks in adapt.py; source extraction executes only pinned builder definitions, not supplied generated C. Existing R28 lifecycle/run_lifecycle.py (commit d3190f56c5c0c81ed492ea83ffdfa7250b368850) supplies recovered stop helper translated manually to C125 and 1401. R25 compact packet builder translated 0B0F→0F54; same 104 bytes length. R25 failure helper resets cursor via actual capture tail 142D, caller return cleanup 133F. Callback helpers at synthetic 7000+, native gate 7200+, reserved scratch C1F0-C1F2. These locations are not claimed free in live firmware or game.
## Reproduce
In a disposable checkout, copy native_replay.py over raw_native.py before running these commands. native_replay.py is the final source with both raw and adapted modes; raw_native.py in the repository preserves the earlier raw-only stage. Decode lifecycle.json.gz.b64 by standard base64 decode followed by gzip decompression to recover exact native lifecycle output.
```
python raw_native.py CAPTURE.gb SAMEBOY.so > raw.json
python raw_native.py CAPTURE.gb SAMEBOY.so --adapted > adapted.json
python audit.py raw.json adapted.json
python lifecycle.py CAPTURE.gb SAMEBOY.so --adapted > lifecycle.json
python audit_lifecycle.py lifecycle.json
```
Exact raw 18 cases, adapted 30, continuous 22 scenarios. Both DMG-B and CGB-E native receipts identical; all payloads 512 bytes from model, no actual SD. Raw capture token timeout D3 leaves cursor incremented, adapted invalidates it. Startup/cleanup and fault states modeled, sticky latch refuses later raw calls (not hardware recovery).
No GBDK archive available for native R28 catalogue rebuild; no R29 menu or live list claimed. Future native catalogue DATA must reserve C000–C1FF (actual driver C125–C129 and synthetic gate bytes), shadow OAM relocation retained, verify final map with compiler. Existing R28 catalogue and geometry preserved as separate qualified fixture tests, not merged.
