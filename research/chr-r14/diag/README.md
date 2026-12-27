# CHR-R14 – Recovered A21 fixture, emulator-only qualification

**DO NOT rename this ROM to GBOS.GB, copy it to EDGB, or attempt an OS override.**
This is an ordinary ROM-only Game Boy homebrew test. The Kaico stock loader's
existence, accepted format, entrypoint and behavior are not established. No
physical cartridge, microSD, firmware, or save was written in this work.

## Reuse and provenance
Recovered `research/chr-r12/romtest/` source & prior receipts from
`chrismilne300/Pixsel-OS-Chromatic` at commit
`5a0c72477563be1bc36e3b2760f0003023e5c397`. 
The prior development is EverBoy A21, reused in CHR-R12. The recovered sources
were verified against Git blob IDs:
- `build_fixture.py`: b77aefea6ce8eec5bc1e42888911ae72ef4d18b4; SHA256 1405607392d9a7e375ca1182b27fa8ace175e2fe3d376c2e0304a86030b032c1
- `test_sameboy.py`: 4fce0190b40dcc8ed762b770dc884b2dfc23016f; SHA256 15633c70b76ccfc3d1589422214de23401de78e67e8e6ea2c5e880a6e7b42703

Both new ROM rebuilds are byte-identical by SHA256 to the earlier recorded
CHR-R12 output; original source unchanged. No commercial game ROMs or boot ROMs
are included. The header contains the standard 48-byte boot compatibility marker.

## Fresh tests (2026-12-27)
- `Pixsel_Preference_Test.gb` — 32768 bytes, mapper 0, no cartridge RAM; SHA256 `5651bcd834dd057983515cbff29e2b54ac63ee0722cc3bc5bd2ff3a0202a334c`
- `Pixsel_Preference_Test.gbc` — 32768 bytes, mapper 0, no cartridge RAM; SHA256 `9625194e4cd042e9da23a8b396d0e3f740f0f37035536c92ca55b4f6f2b80dd1`
- Newly compiled SameBoy v1.0.5, pinned commit `ea667ad79aa28409f034b1fd6da7304e1844750d` from `LIJI32/SameBoy`. All compiled Core files were verified against Git blob IDs listed in `sameboy-source-blobs.txt`. Debian GCC 14.2.0, library SHA256 `dca4b1d6e8dd7180317ef0e21e7bdc428ac68d916cdedad2827111aaedd84879`.
- Original minimal bootstrap with real SameBoy CPU/PPU/APU; this is **not** the retail boot ROM and **not** Chromatic's FPGA.
- 8 independent key indicators PASS on both models.
- Pressing A gives 8 bright frames and 7 tone-active frames during hold; second press works; no repeated pulse during prolonged hold; estimated 512 Hz pulse on both.
- New SameBoy memory-write callback recorded **2,424 (DMG)** and **3,451 (CGB)** CPU bus writes (including bootstrap), exactly zero cartridge-address writes (`0000–7FFF`, `A000–BFFF`), exactly zero serial data or control writes (`FF01/FF02`).
- Old receipt and fresh functional receipt compare byte-for-byte identical.
- Static opcode audit confirms direct writes are only WRAM/VRAM and on-console I/O; indirect copies bounded to VRAM `8000–814F`, `9800–9BFF`; non-nested CALL pushes at `DFEE–DFEF`.
- No auto-repeating visual heartbeat, but an interactive screen/pulse confirms execution.

Known limits: ordinary Game Boy mapping and bootstrap assumptions only. A flash
cartridge can perform its own flash writes even if this ROM never does, and the
stock menu may save cached SRAM. A cartridge OS loader may use a completely
different initial mapping and ABI; this does not prove that route. No wireless
transfer, SD read/write, cart loader, real hardware or recovery qualification.
No arbitrary addresses or commands were sent. This is not a cart firmware or
file-transfer implementation.

## Reproduce in host-only environment (Python 3, Pillow, compatible C compiler)
Acquire the pinned SameBoy checkout from the official repository, verify blobs
against the manifest (or use the checked source directory here), and from this folder, recover the three exact previous files from the R12 commit above. The following commands assume a local checkout containing that commit:
```sh
# local host only
mkdir -p reused/source_a21 reused/evidence fresh
for f in build_fixture.py test_sameboy.py; do
  git show 5a0c72477563be1bc36e3b2760f0003023e5c397:research/chr-r12/romtest/source_a21/$f > reused/source_a21/$f
done
git show 5a0c72477563be1bc36e3b2760f0003023e5c397:research/chr-r12/romtest/evidence/sameboy-receipt.json > reused/evidence/sameboy-receipt.json
python reused/source_a21/build_fixture.py
python static_audit.py
(cd sameboy-v1.0.5 && cc -shared -fPIC -O2 -DGB_INTERNAL -D_GNU_SOURCE -DGB_VERSION='"1.0.5"' -Wno-multichar -o libsameboy.so Core/*.c -lm -pthread)
python make_trace_harness.py
python reused/source_a21/test_sameboy_bus_trace.py sameboy-v1.0.5/libsameboy.so
cmp fresh/sameboy-receipt.json reused/evidence/sameboy-receipt.json
```

Publication recommendation: retain source scripts, receipts, bus-trace JSON and
small PNGs; refer to pinned SameBoy upstream rather than duplicating its code or
binary. ROM may be rebuilt using the exact prior source. Do NOT publish under
an installable firmware name. 
