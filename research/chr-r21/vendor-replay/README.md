# CHR-R21 — Actual archived routine CPU replay
28 December 2026. SameBoy v1.0.5 revision ea667ad79aa28409f034b1fd6da7304e1844750d. Exact owner archive and ROM SHA-256 pins in scripts and receipts. Synthetic blank ROM and bounded fetch callback supply exact archived bytes only for selected routines. No vendor image created or returned. No device or external card access. All non-WRAM CPU writes blocked during archived execution. Scripted token and failed-read stubs are not physical hardware emulation.

Run:
```
python3 token_helper_replay.py /path/to/owner.zip /path/to/pinned/libsameboy.so
python3 cache_replay.py /path/to/owner.zip /path/to/pinned/libsameboy.so
```
Both receipt outputs reproduced byte-for-byte on rerun. Initial harness lacked a framebuffer callback and crashed; fixed before tests with SameBoy RGB/pixel setup.

Token helper: scripted token on polls 1, 17 and 65536 returned normally. Missing token after 65536 polls ran cleanup once, with two attempted cartridge writes blocked, then returned to the wrong synthetic address with stack two bytes too far advanced. Actual instruction execution of original archived helper, not only static prediction.

Two cache wrappers: synthetic lower-level failure followed by same-LBA repeat returns apparent success with zero new read calls and unchanged stale buffer. Each wrapper tested two LBAs; eight calls total. Repeated cached access cannot constitute an independent sector read.

No physical interface, recovery, installed revision, or transfer timing qualified. Retain R19 independent reads and R21 reference gate, no deployable override.