# CHR-R24 — Compact initialization command transport
Status: isolated actual SameBoy CPU execution; **no physical access or firmware image**, not a release candidate.

## Reuse and exact inputs
Owner archive SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; EDGB/GBOS.GB SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Recovered Pocket Milo SameBoy SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. R22 timeout r22_repair_replay.py SHA256 a741dd9311c7b716185da7f07d51178b31971a12f69197ee398e028123f51227. Reuse that file and token_helper_replay.py from R22 research branch commit 4c5bff9c60665f96285d13e715898cccd4f9e308.

    python command_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR
    python full_command_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR

Both use blank ROM in emulator with restricted read callback to supply only approved routine slices or synthetic replacement bytes. All non-WRAM writes explicitly blocked. JSON normalized to corresponding *_receipt.json; SameBoy diagnostic notices preserved in *_stdout_tail.txt. Exact runtime baselines have R22 bounded-ready corrections active so comparison isolates status propagation/compact command implementation.

## Actual CPU results
R23 found ten of fourteen unchecked CALL 021F sites in the original command function at 0975. First variant changes only its transport tail (0A8B–0B0E), retains original lengthy argument packing, original 091D CRC7 helper, original mode calls 0222/0225, bounded 021F lower wrapper. Transport becomes shared one-byte sender; carry is checked after each call. A timeout aborts the command via balanced frame, reports E=FF (existing no-response convention) and carry set. A healthy raw E=D3 response is not mistaken for timeout. This is not physical stream reset. Existing 0975 callers have not yet been guarded.

First variant: 93 vs 132 bytes, 39-byte in-place reduction. Full variant then preserves the existing contiguous local packet format, replacing compiler-generated shifts of four argument bytes with equivalent reversed copying, still reuses 091D CRC7, same 25-byte local ABI and bounded command send. Full variant: **124 bytes vs 410 bytes stock; 286 contiguous candidate bytes at 09F1–0B0E**. Does not assume any of the previous padding caves.

Each variant executed 36 assertion-backed CPU trials (18 baseline and 18 repaired); all passed. Each includes reset CMD0 and interface CMD8 known CRC byte, full-width argument 12345678, raw D3 data, delayed reply, last allowed reply, no reply, delayed-ready, and readiness timeout at each of the ten original call contexts. Independent CRC7 reference and exact command packet bytes checked, correct ABI return with stack balanced. Notably original retry loop allows **2049 extra response polls** after the first response check (stock counter checks prior count), preserved exactly. All ten timed-out contexts stop at failed transmit, wait exactly 65536 status reads and do not receive or send subsequent bytes; old routine on initial timeout continues to further bytes. E=FF and carry set on timeout, carry deliberately clear on successful completion. Healthy command byte/data sequences are identical; caller-visible flags are not claimed identical to original.
Each variant separately blocked 8736 attempted cartridge register writes, zero effective.

## Static fit and next gates
Pinned R08 CFG walker roots 0100/08E5, opcode table from R22: outside 0975–0B0E, ten aligned direct references into range, all CALL 0975 (0C3A 0C91 0CB6 0CF7 0D49 0D66 0D96 0DBB 0DE2 10CE). No aligned direct interior reference observed. This is evidence for a candidate relocation/reuse area, not proof of safe physical placement. No computed pointer, alternate bank, physical mapping or stock loader compatibility is claimed. No composed installation tested. R23's provisional ~146 helper bytes may fit within the newly identified 286 candidate bytes before additional guards, but do not count as a release budget.

0975 callers adjust stack using ADD SP,+5 (which overwrites carry), so further guarded caller propagation required; in particular 0C3A performs five dummy clocks before checking status and 10CE may retry. Direct 021F calls in init 0BD2 at 0C4A/0D0F/0D1E remain unguarded, while 0C0D was covered by R23 separately. 0B0F uses distinct unchecked hardware transfer paths 0219/021C; not qualified here. Physical SD framing, hardware recovery, safe candidate mapping, mounted filesystem read and file listing remain unverified.
