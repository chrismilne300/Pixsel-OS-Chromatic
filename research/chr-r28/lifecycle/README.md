# CHR-R28 continuous synthetic read lifecycle

**Internal test only.** No device access, no firmware/ROM export, no physical SD
init, CRC, timing, end-of-busy, mapping, recovery or write safety claim.
Owner archive bytes are exposed only by pinned R26 SameBoy read callback.
The source and logs here contain no archive or vendor firmware image.

## Reuse and reproducibility

Exact R26 cpu_provider.py (R26 branch content pin
5700cad427658a78a264682b4644d4a4c203bfb49ebbdd7a9c9ba885d094ecfd),
its prior-pins manifest, existing R25 composed helpers and R27 native ABI
adapter patterns. Follow R26 README for staged R22–R25 paths. Use owner archive
c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455
and SameBoy lib
314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c.
GBDK 4.4.0 original archive pin
8a292e767610ccfa73c2c14d73e7900075b425f68329f1a8eb7697015915edad.
Run in scratch only (the temporary ROM is not deployable):

    /path/to/gbdk/bin/lcc -Wl-b_CODE=0x1200 -Wl-b_DATA=0xc100 -Wl-m -Wl-j -o lifecycle.gb lifecycle.c
    PYTHONPATH=/path/to/r26/cpu python run_lifecycle.py lifecycle.gb OWNER.zip libsameboy.so PRIOR_ROOT > trial.raw 2>trial.stderr
    python audit.py trial.raw > receipt.json

Python scripts require assertions enabled. SameBoy can append its debugger
message after the JSON; audit consumes the first JSON object.

## Candidate and corrected invariant

The native test initializes C001–C005 once per boot of each independent
scenario. No reset between calls; an instrumented unexpected native write
to those addresses after any driver return fails the test. The existing
recovered 0E5F caller runs actual 0B0F CMD18 and 0FDD CMD12. Consecutive
LBA continues the currently modeled stream without a new CMD18. Retrying
the same LBA, jumping forward or closing sends actual CMD12. Native ABI
caller retains E status and balanced stack.

After successful CMD12 return, a 36-byte **fixture-only** candidate at
0AE8–0B0B (39 bytes had remained; 3 remain) conditionally polls the existing
bounded 03F5 ready helper. Only if the modeled cursor indicates an active
stream does this occur; the inactive cursor emits neither a command nor
poll. The original stop entry 0A24 is redirected to that test candidate;
actual recovered 0FDD command path and 0B0F compact command preserved.
Recompute Z on timeout because caller_stop uses RET Z and exhausted ready
helper can leave Z set even when carry indicates failure. The first
development run caught this exact error: a CMD18 attempt while the model
was still stop_pending. The corrected gate restores E=FF, Z=0, carry=1
and does not allow restart. The earlier failed development output was not
retained as final receipt; this is the observed and corrected defect.

Synthetic status BF00 bit 6 models controller readiness, not a verified
physical SD-card busy-release handshake; using it after CMD12 is an
explicit hypothesis requiring separate electrical evidence. The test
backend treats successful command response as stop_pending, then returns
ready after exactly three status reads, or never ready for selected
timeouts. New command while pending/active is rejected by the model.
This synthetic backend never resets itself at new host call boundaries.
All command/address bytes and payloads are checked, no real device access.

A request at FFFFFFFE or FFFFFFFF would collide with the driver's
FFFFFFFF inactive-cursor sentinel on advancement, so the test adapter
rejects >=FFFFFFFE before native dispatch. FFFFFFFD succeeds and
explicitly closes via CMD12. Geometry/capacity validation and a real
session lifecycle must enforce this before starting the stream as well.

## Results

DMG-B (2) and CGB-E (517) each 12 scenarios; identical receipts including
native instruction counts, command sequences, stack balances and modeled
backend states. 46 driver calls, 46 command attempts (20 CMD12/26 CMD18),
24 copied sectors, 5,098,240 SameBoy run iterations, 930 blocked cartridge
write attempts, zero effective writes. All faults cause native terminal
session flag, output buffer cleared on failed read, no later raw call.
Native read_one is a local fixture function, not exported API.
The terminal trial issues a deliberate next read, which is refused with
E1 and does not reach driver. A failure may leave modeled backend reading
or stop_pending; this is not an observed safe physical recovery and no
blind retry, cursor reset or further device command is authorized.
Closing an inactive stream and upper sentinel preflight are tested.

Receipt contains command packet and status counts, SHA256 of successfully
CPU-copied synthetic sectors, count of blocked attempted writes and exact
mode outcomes. Independent audit compares both complete result sets and
recomputes payload hashes using the fixture pattern.

The native test is displayless; GBDK shadow OAM overlap is tracked by the
separate R28 memory work. This code is *not yet* the catalogue transport
bridge, does not implement real SD initialization/card identity or actual
known-sector integrity guard, and has no physical mapping proof. Keep
R27 firmware and prior research untouched; integrate only in disposable
host-emulated fixtures until the outstanding safety gates are qualified.
