# R22 Kaico timeout repair: isolated CPU experiment
No ROM is emitted, no hardware APIs are used and no cart writes are honored by
the emulator callback. Owner archive required; checks pinned SHA-256 of archive,
overlay and recovered Pocket Milo SameBoy .so. Source only. Synthetic 0x7000+
callback instruction space is not a claimed free region of the owner image.

## Changes exercised
* 0x042B: replace erroneous first BC pop on token timeout with carry set; the
  existing final BC pop restores BC once; E=D3. Success retains BC and E and
  clears carry via token comparison.
* Copy helper 0x0430: runtime-only redirect preserving argument stack prefix,
  reject low count zero and high nonzero before touching cartridge mode, return
  immediately on carry from token helper; reuse payload/tail/cleanup routines.
  Failed second sector still leaves first sector in RAM; never publish partial
  request and only allow single-sector production calls until full transaction
  invalidation is verified.
* Ready helper 0x03F5: bound missing ready to 65,536 status reads, preserve BC,
  carry clear on success/carry set on timeout.
* Byte wrapper 0x03AE: after blocked transmit attempt, respect ready carry;
  return E=D3 and do not read RX when timed out.
* Stop 0x0FDD: wrapper normalizes inactive success E=0 and carry clear, active
  status E propagated via carry; preserved exact routine invalidates cursor
  even when mocked command response E=D3. Command transport 0x0B0F is stubbed.

## Test
Run `python3 r22_repair_replay.py OWNER.zip libsameboy.so` with companion
`token_helper_replay.py` in same folder. SameBoy native library may append a
diagnostic phrase to stdout after JSON; supplied receipt retains JSON and
separate stdout-tail transcription. No replacement OS or ROM file is created.
Fixtures script byte values and status and use blank mapped ROM, with exact
owner instruction bytes supplied through read callback. CPU execution uses
SameBoy. Non-WRAM writes are rejected; this does not model physical bus state,
command side effects, or actual cartridge readiness.

21 cases assert real instruction behavior (4 token, 6 copy, 4 ready, 4 byte,
3 stop). A baseline replay independently reproduces wrong stack return on
missing token using the same pinned library. Copy tests assert payload write
counts and hash of whole 1KiB RAM buffer. No CRC semantics are inferred: exact
stock copy consumes 512 bytes and one tail byte after token, and corruption /
wire trailer semantics remain outside the scope of this repair.

## Unresolved deployment gates
- Full ordinary caller 0x0E5F still needs stop-error propagation and
  failed-transfer cursor invalidation; initialization paths still need complete
  propagation of lower-level new errors.
- Stop command back-end stub is not physical command completion evidence.
- 65,536 poll count is an instruction/fixture bound, not a measured wall-clock
  or physical readiness timeout.
- Physical placement and runtime overlay entry contract not established.
- No on-device writes/test, no changes to clone-protection code, no stock
  firmware modification, and no build intended for the microSD.
