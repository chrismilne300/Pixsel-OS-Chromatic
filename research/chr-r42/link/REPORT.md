# CHR-R42 — Pixsel Link read-only media qualification (host fixtures)

## Reuse and source receipts

- Existing Pixsel Link Android Lab18N: private `chrismilne300/Pixsel-Link` commit `160356304831a9fb02246b905ebb27b399f21332`. Retrieved exact source, checked Git blob hashes with `git hash-object`: MainActivity.java `f142a3c9c5960580bafabd72daf6f73eacbb07d6`, Profile.java `d78794dfa42477afe5940a9aa90da01ef3c7fd5c`, lab18n/README.md `a2bdfd3749fb3efc79cc72636fc5e6c1ee727076`, AndroidManifest.xml `b5dede5533aca0c99cacbcd3d0e89dd1ce66faed`. Master integration README commit `8a3aef35388df208474c5525d9e921991970c5ba`, Git blob `94e4522c7d65ae845101f628ace4f80fded4f745`. CHR-R24 recovered README Git blob `92bdc2961cd11b8bb74799f9637baa4d7cab4334` from dev/chr-r32.
- Lab18N provides existing BLE/GATT diagnostic app, encrypted nonce echo, neutral HID, main-thread view updates and lifecycle cleanup. It has no INTERNET permission; not a Wi-Fi filesystem client. Preserve this app and diagnostic modes. Master integration describes outbound text/console flow and distinct Shiny Relay sender; neither establishes a cartridge filesystem transport.
- Magic Trick beta.40 pinned commit `9dc18ecb9a589351354b14075f31cc36bcf046de`; `installer/library.py` exact Git blob `4fc52915ef4a624667d9b08b0eb717f54f165163`; `mcu/main/wifi_files.c` exact Git blob `40daa237af5d96ceffca80ee980c6154dd7ad004`. The latter documents actual beta40 session/list/file/checksum semantics on internal storage. Its existing transport is not proof of a Kaico microSD bridge. No upstream vendor blob or private Pixsel Link files included here.

## Reusable design

`pixsel_readonly.py` loads audited class definitions from exact pinned existing upstream library (Target, WifiTarget and errors). It reuses request construction, pairing token, list parsing and CRC+size readback instead of reimplementing them. It adds an injected callback, no network opener, an allowlist of POST /api/session and GET /api/media, /api/list, /api/file, /api/checksum, bounded input and path validation. Upstream returns [] after a 404 and may cache lists; the gate rejects 404 and refreshes the list deliberately. Only .gb/.gbc payload reads; no filesystem writes. Session POST is fixture-only pairing, no device writes.

For the proposed Kaico adapter, GET /api/media requires explicit JSON backend=kaico_sd, media_id token, epoch positive integer, present=true, read_only=true, qualification=fixture. List/file/checksum requests and responses require matching X-Pixsel-Media-Id and X-Pixsel-Media-Epoch; responses rejected on missing or mismatched binding, identity refreshed before/after operations, stale selection closed. This is a proposed Pixsel extension to existing Magic Trick protocol, NOT a claim that beta40 MCU implements it. A genuine beta40 target without this extension remains explicitly labelled chromatic_internal_sd; it is not independently attested as Kaico. Physical qualification is deliberately refused by this fixture client.

`android/com/pixsel/link/lab18n/ReadOnlyMediaGateway.java` is a new typed, transport-independent application seam in original Lab18N package, intentionally not an Activity replacement. It exposes selected backend, fresh listing, and CRC-verified ROM bytes using a Wire interface. It requires identity and epoch checks for Kaico fixtures and refuses physical qualification. Future Android work: implement strict wire parser, explicit user-selected backend on existing Activity, network permissions and lifecycle handling review, then integrate with qualified hardware bridge and actual Android tests. Current work leaves official firmware, BLE modes and private code untouched; no APK, actual network session, physical cartridge or live save operation.

## Reproducible fixture tests

Requires Python 3 and exact upstream `installer/library.py` with Git blob hash above. Example:

```sh
python test_pixsel_readonly.py /path/to/beta40/installer/library.py
cd android
mkdir -p /tmp/r42-link-java-classes
java BuildHost.java -d /tmp/r42-link-java-classes \
  com/pixsel/link/lab18n/ReadOnlyMediaGateway.java \
  com/pixsel/link/lab18n/TestReadOnlyMediaGateway.java
java -cp /tmp/r42-link-java-classes com.pixsel.link.lab18n.TestReadOnlyMediaGateway
```

Executed: Python 27/27 passed, Java 18/18 checks passed (raw host-test.log, java-test.log). The mock payload is synthetic 32768 bytes, not a captured physical ROM. Cases include fresh empty vs absent, explicit backend distinction, physical rejection, CRC and size mismatches, missing/wrong binding, mid-read media swap, invalid path, duplicate/case collision and method/route rejection. Host-only; no device, no sockets, no card writes. No physical SD access or wireless transfer established by these tests. No actual phone app build or deployed firmware.

Hardware gate: before any physical read, verify exact cartridge interface and register-mode transitions from the known working reference; select actual cartridge media identity and validate live filenames against a known sacrificial microSD containing user-owned test ROMs. Do not substitute a printed cache or internal SD listing. Keep all write and flash operations disabled pending separate approval and recovery evidence.
