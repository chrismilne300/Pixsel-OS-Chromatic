# CHR-R49 — stock startup settings writes and failed-read cache hazards

2026-12-29. Parent c8188e8adb8a708306d2ecf3ef22f2ce4d8998a8 (R48). Exact owner's integrity-warning 32768-byte capture SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd, not authenticated firmware recovery. No device, physical I/O, deployable ROM, or writes forwarded. Genuinely new evidence beyond R47.

## Stock mode startup is not a guaranteed read-only path

R47 showed cold stock startup may mirror all 32768 bytes into banked cart aperture before menu. Even warm marker path, which skips that mirror, reaches the following sequence:

- 4B79 invokes recovered SD enable entry 0216. At 4B87 request 00D7 bytes through allocator 4CC4, stores returned pointer at D97C/D97D.
- 4B95 invokes 5DA5 **before disk init at 4BAD** and FAT mount at 4BC6.
- 5DA9 calls vector 0246 -> 05E1 (059C,056B) selecting logical bank 0017 via six selector stores. At 5DBD, copy helper 73B7 copies 215 bytes from A000..A0D6 into WRAM. 5DD1–5DDE tests trailing signature against 55 AA.
- On either-byte mismatch, 5DDF clears WRAM settings and constructs defaults. At 5E1F call 5D87 selects same bank and copies settings back through 73B7, reversed source/destination. 215 bytes written to logical window A000..A0D6 before default-settings UI and first SD read. Physical backing storage is not known.

New exact native CPU callback tests execute 5DA5 and its selector/copy/default routines, synthetic settings source and seeded WRAM allocation pointer D8A2 (expected from 4CC4 with initial D979/D97A=1800). All cart writes suppressed. Valid-data return or stop before 5E22 UI:

| Synthetic signature | Read bytes | Blocked selector stores | Blocked logical payload writes |
|---|---:|---:|---:|
| 55AA | 215 | 6 | 0 |
| 5500 | 215 | 12 | 215 |
| 00AA | 215 | 12 | 215 |
| FFFF | 215 | 12 | 215 |

Both DMG-B and CGB-E agree. No inference that currently valid settings imply a write-free full stock boot. Do not force reset/alter markers to observe this path.

## C0 initialization status routes to normal game launch

At 4B34, call 4B78 returns status E. 4B39..4B40 conditionally invokes normal launch 54F9 if E=C0. R47 recovered C0 from two unsuccessful SD reset-helper attempts. Other nonzero tested statuses C1/D3 reach 6C50 error display; zero reaches 08CD catalogue. R49 executes exact dispatcher with 4B78 result mocked, stopping **before** each downstream routine. No failed-card boot or cart action executed.

This offers a plausible explanation for Chris's observation that R17P booted on his Kaico/Chromatic even with no SD card: a C0 failure may select retained game data via existing launch path. It neither proves which failure occurred on his hardware, nor authenticates what region holds that game, nor verifies its physical mode. Do not use removing SD as an entry/reentry procedure or as evidence of safe stock mode.

## Same-LBA retry after transport failure can falsely succeed

Wrapper 1741 checks cache key C136..C139. On miss 1767..1778 stores key **before** transport call 1791 -> 1283; no failure invalidation before return at 1796. On hit 1765..1766 returns E=0 without transport. Wrapper 1797 likewise checks C13A..C13D, stores key at 17C1..17D2 before 1824 -> 1283, and returns E=0 at 17BD..17BE on hit. Latter adds a sector offset (zero in isolated tests).

R49 executes both exact wrappers, intercepts transport 1283, checks passed four-byte LBA, destination/count. No data copied by mocked transport. Both wrappers/models run success and D3 status cases. D3 sequence LBA64/64/65 returns D3/00/D3 with transport counts 1/0/1. Retry thus can report false success with stale/invalid buffer; R47 cursor hazard remains independent. Retain R46 terminal-on-error gate, do not expose stock repeated read status as proof. Never retry in same unqualified stream.

## Results and reproduction

24/24 bounded expected-outcome tests (8 settings, 8 dispatch, 8 cache); 105718 actual SameBoy GB_run calls. Native callback binding source R43 Git blob 965eb8422c1849dc9cd79491a8f711b6281ffeae; same R47 recovered SameBoy 1.0.5 .so SHA256 b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245. Settings source, menu init and transport returns modeled. No cart effects forwarded, actual SD data neither acquired nor claimed.

```sh
python boot_settings_replay.py '/path/to/owner_capture.gb' /path/to/pinned/libsameboy.so /path/to/R43/entry_replay_new_lib.py > receipt.raw
python -c 'import json,pathlib;print(json.dumps(json.JSONDecoder().raw_decode(pathlib.Path("receipt.raw").read_text())[0],indent=2))' > receipt.json
```

Input vendor firmware never emitted; metadata only.

## First real sector implication

No established non-writing stock-mode entry/reentry. Passive equipment can receive signals without injecting commands; this does not make stock startup read-only. Unknown bank payload stores, possible cold mirror, and C0 game launch need mitigation before separately approved hardware experiment. Capture should cover entire startup, actual SD read and exit, not just selected SPI read packets; independently correlate cartridge writes and recoverable exact storage backing. Isolate backed-up media and live saves. Do not trigger missing-card reset, force settings defaults, alter stock markers, load OS overlay or another diagnostic ROM. Physical qualification remains blocked.
