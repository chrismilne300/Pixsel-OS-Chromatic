# CHR-R43 Pixsel Link: strict fixture wire adapter

## Provenance and decision

* CHR-R42 was recovered from branch `dev/chr-r32`, immutable commit
  `cec52408a2787996acd25a3badb52cb00989965a`. The GitHub connector's returned
  blobs were compared with the preserved local source using `git hash-object`.
  R42 gateway: `3389f1afbb1391c50219afa66ef193607e9aec2c`; R42 tests:
  `4db704f23d3c74b4f95e715166971e464a04798f`; R42 report:
  `959c427193a02810f2707e3e39882b552a928ba3`.
* The unchanged original R42 `ReadOnlyMediaGateway.java` and test class are
  compiled as dependencies, not duplicated in this checkpoint.
* R42 report pins actual previous private Pixsel-Link Lab18N baseline
  `160356304831a9fb02246b905ebb27b399f21332`. No Activity or APK changes:
  the existing BLE diagnostic and HID features are not touched.
* Magic Trick v1.0.0-beta.40 source commit
  `9dc18ecb9a589351354b14075f31cc36bcf046de`. Verified exact MCU file
  `mcu/main/wifi_files.c` Git blob `40daa237af5d96ceffca80ee980c6154dd7ad004`
  (session response line 161; NDJSON directory line 304; checksum line 432).
  Existing pinned installer `library.py` blob
  `4fc52915ef4a624667d9b08b0eb717f54f165163`, reused by the R42 Python
  client, documents same POST session and GET list/file/checksum framing,
  including leading slash and percent encoding; existing read() verifies
  checksum and byte count. Upstream _list() handles 404 as empty; this
  adapter deliberately rejects it to distinguish absent/missing media.
* The Java adapter implements a narrow compatible wire subset; it is not the
  upstream Python source rewritten wholesale or an alternate FAT driver.
  It reuses the existing typed R42 gateway and its directory/read logic.

## New code

`android/com/pixsel/link/lab18n/FixtureWifiWire.java` is a plain Java,
injected-stream-only implementation of the existing R42 `Wire` interface.
It creates exact POST /api/session (six-digit code; no token sent), then
GET /api/list, /api/file, /api/checksum. The proposed R42 Kaico extension
adds GET /api/media with explicit `backend=kaico_sd`,
`qualification=fixture`, present and read-only booleans, ID and positive
epoch. The latter binding is supplied on file/list/checksum requests and
must be echoed exactly by the replies. This extension is **not implemented
or attested by upstream beta40 hardware**.

Internal media is always labelled CHROMATIC_INTERNAL_SD and does not call
/api/media. Internal response headers cannot claim Kaico. The first Kaico
fixture identity is latched; a subsequent change or missing media closes
the wire. Response or parsing faults also close it. R42 gateway pre/post
discovery and CRC+size comparison are unchanged. A gateway-only CRC or
size mismatch refuses returned bytes but does not itself necessarily close
the adapter; this is the existing R42 behavior.

Path query uses UTF-8 percent encoding of the leading slash and the
relative path. Both Gateway and Wire validate path and ROM extension (read
payload .gb/.gbc only), including direct Wire calls; no save payload
route or writes. ASCII slash means separator, not part of a filename.
Strict decoder rejects malformed UTF-8/UTF-16, duplicate JSON keys,
unknown schema fields, arrays/nested objects, null/floating/negative
numbers, malformed escapes, trailing data, invalid rows and locale-root
lowercase collisions. This is closed-schema subset, not a general JSON
library or complete FAT Unicode folding implementation. Integer values are
bounded; folders are size zero. NDJSON is limited to 1 MiB and 4096 rows,
each object limited to 65536 characters; file body to 8 MiB and other
responses to 65536 bytes. Streams are read at most one byte beyond limit
and closed after use, including faults; duplicate relevant headers,
bad Content-Length, unexpected encoding, non-200 and stale/missing
bindings are rejected. Bounded byte-stream read does not itself supply a
network timeout; any future authorized real transport needs a separately
qualified timeout/lifecycle, destination pinning, redirect and permission
review.

There are no host sockets, device addresses, serial interfaces, controller
commands, network permissions or mutation APIs. A FixtureExchange is a
trusted *in-process test fixture*, not evidence that the bytes came from
physical Kaico. No real transport implementation provided.

## Reproduction

Run from repository root with a Java 21 JDK. The existing R42 BuildHost
source launches the javac API (direct javac not installed in this executor).
No Android dependencies or Gradle involved.

```sh
BASE=research/chr-r42/link/android
NEW=research/chr-r43/link/android
PKG=com/pixsel/link/lab18n
CLASS=/tmp/r43-link-java
mkdir -p "$CLASS"
java "$BASE/BuildHost.java" -d "$CLASS" \
 "$BASE/$PKG/ReadOnlyMediaGateway.java" "$BASE/$PKG/TestReadOnlyMediaGateway.java" \
 "$NEW/$PKG/FixtureWifiWire.java" "$NEW/$PKG/TestFixtureWifiWire.java"
java -cp "$CLASS" com.pixsel.link.lab18n.TestReadOnlyMediaGateway
java -cp "$CLASS" com.pixsel.link.lab18n.TestFixtureWifiWire
```

Executed OpenJDK 21.0.13.1 in current workspace:
* New fixture stream checks 66/66 PASS; `wire-test.log`.
* Exact R42 gateway regression 18/18 PASS; `r42-regression.log`.
* Positive read is 32769 synthetic bytes (not a playable ROM, not from
  user's SD) returned in 113-byte fragments with CRC verification. Payload
  is deterministic and exercises arbitrary binary including nulls and final
  partial chunk. Root and nested directory rows, Unicode names and
  special percent-encoded characters; freshly changed namespace.
* Rejections include duplicate keys/headers, stale media, invalid UTF-8,
  unsafe names, malformed numeric metadata, absent media, mutation paths,
  oversized body with and without a declared length, truncation, redirect,
  encoding, bad CRC and closed session. No extra dispatch after latch;
  responses closed.
* SHA256 adapter
  `f85a539022b988772131b6ff0f203b4830e5c577be2806712f9f469b9f153575`;
  tests
  `08915236b487debcfcb6fc50cf34bb802214a9a7dc7db7d79e2e7ae955729b5f`.

## Remaining gate

Real Kaico mode entry, physical SD sector provider and safe mapper/peripheral
ownership remain prerequisites. No APK built, installed or run; no physical
reads or writes, original firmware, cartridge firmware and saves untouched
by this work. This is readiness of the host application-facing adapter only.
