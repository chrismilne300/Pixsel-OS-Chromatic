# CHR-R23 — read caller / early-init protection
Status: offline actual SameBoy instructions with scripted command responses; no physical access, no image output; not a release candidate.

## Exact inputs and reproduction
Owner archive SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; archive member EDGB/GBOS.GB SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Recovered Pocket Milo SameBoy SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. Reuse exact CHR-R22 timeout folder at commit 4c5bff9c60665f96285d13e715898cccd4f9e308, r22_repair_replay.py SHA256 a741dd9311c7b716185da7f07d51178b31971a12f69197ee398e028123f51227; companion token_helper_replay.py same R22 folder. Original versus repaired callers use R22 lower repairs in both cases so the original stack bug cannot confound comparison.

    python caller_replay.py OWNER.zip /absolute/path/libsameboy.so /absolute/path/chr-r22/timeout
    python init_replay.py OWNER.zip /absolute/path/libsameboy.so /absolute/path/chr-r22/timeout

Both tools load a blank ROM only, inject original code through restricted read callback; all non-WRAM writes blocked. Status scripts at 0B0F (not physical commands). Output JSON normalized into *_receipt.json; SameBoy may append diagnostic notice captured separately.

## 0E5F ordinary read caller (18 assertions-backed CPU trials)
Unmodified caller at 0E88 neglects stop status. A failing CMD12 fixture response D3 falsely leads to CMD18, copies 512 bytes, returns zero. Cursor advances before transfer at 0EE6/0EFC; failed copy leaves cursor advanced. Two modified call operands and 15 synthetic OOL bytes (9+6) use original epilogue 0F1B and cursor invalidator 1009..1017. Nine baseline and nine guarded trials: inactive start, active stop success/error, start error active/inactive, sequential success/timeout, new stream timeout and wide 32-bit LBA. Guarded stop errors return D3, no start stream, zero payload bytes. Guarded copy timeouts return D3 and set cursor FFFFFFFF. Valid transfers preserve original payload SHA, 32-bit cursor and return ABI. Zero effective writes; 115 cartridge-register attempts blocked including control bytes across all tests.

Cursor invalidation is not physical stream reset. Terminal fail-closed session after any error; no automatic retry, no file or sector publication until complete reference proof. Stop response fixture tests do not establish bus readiness or safe cleanup.

## 0BD2 startup (10 assertions-backed CPU trials, bounded early paths)
Five baseline and five guarded tests: reinit stop success/error, fresh stop error, fresh first-clock timeout and successful 32 dummy clocks. At 0BED original code discards failed stop D3, sets C005=1, returns success; at 0C02 original sends 32 dummy clocks despite failed stop. At 0C0D original ignores bounded byte wrapper timeout and continues 31 further bytes. Shared new 13-byte stop abort guard clears C005 and uses existing 0E1F epilogue, and 9-byte first-clock abort helper retains carry then restores caller stack. New code uses 22 synthetic OOL bytes; 2 modified call operands and 1 replaced 3-byte instruction span. Reinit error now D3,C005=0; fresh stop error emits zero clocks; first-clock timeout emits one blocked transmit, 65536 polls, zero reads and no follow-up, D3, balanced caller return; healthy first 32 clocks unchanged and stop at same 0C1B checkpoint. 183 cartridge-register attempts blocked including control bytes, zero effective writes.

## Remaining risks
Full startup unqualified. Prior pinned CFG walker maps 14 direct calls to 021F:
0975 command routine: 0A92 0A9B 0AA4 0AAD 0AB6 0ABF 0AC8 0AD0 0AD8 0AED.
0BD2 init: 0C0D 0C4A 0D0F 0D1E.
None originally checks carry; only 0C0D covered by new guard. E=D3 must not become universal sentinel: E is a byte data register, new timeout flag is carry. 0975 wrappers and callers use raw E for response classification, including 0D2E interpreting a data bit. True error propagation is necessary. Main entry call 493F to 0BD2 does check E and exits before 10E1 on error (4942..494A). Other stop call sites not covered: 0F47, 1056 and 108F (outside selected read path). No verified physical code placement or SD framing. No changes to physical firmware, recovery or saves. No clone-check edits.
