# CHR-R22 — Kaico SD read repair qualification
Project: Pixsel OS Chromatic Edition. Date: 2026-12-28.
Status: isolated CPU repairs qualified; complete physical read/listing NOT qualified. No installable ROM, no firmware flash, no device access.

## Reuse and exact provenance
- Base: CHR-R21 commit 9682b4361a408d45f9f344f4fc89a7553213e3b2. Preserve R16 FAT parser, R17 native listing, R19 provider, R20 handoff and R21 gate; do not regenerate the menu.
- Owner archive Kaico-GB-GBC-Flash-Cart-Firmware.zip SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; EDGB/GBOS.GB SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae.
- Recovered Pocket Milo SameBoy dynamic library SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c. Its recovered pinned SameBoy 1.0.5 source archive SHA256 acf9b3438f656090af1157b827a7812d90d16f4a1afbe38382f15308563289aa. This is a different library binary from R21, with identical four baseline token scenarios (except library hash). Not a new physical measurement.
- R02 diagnostics/chr_r02_sector_model.py SHA256 ea4de4badaa48390fcdde8d0c12b0c7e4566dfaf8a29eb1e3bbdc862cd13459d: reused independent verifier.

## Results
| Component | Result | Scope |
|---|---|---|
| Archived timeout path | 4 baseline scenarios reproduced; missing token returns C200 instead of C100, SP D002 instead of D000 | Actual archived CPU code, scripted stream |
| Timeout repairs | 21/21 scenarios passed; valid copies 512/1024 bytes; bounded polls; invalid count rejected; 28 cart writes attempted and blocked | Callback-only code substitutions and scripted backend; not deployed |
| Cache wrappers | 4 false successes reproduced in 8 baseline calls; 24/24 preferred repaired calls | Original requested-address tags preserved, always dispatch, lower backend scripted |
| Rejected cache alternative | 24/24 isolated calls but violates stock tag consumers | Not selected |
| Actual archived 0430 buffer path | 4 trials copied 512 bytes; returned success even when payload or trailer corrupted | Scripted stream; only one CPU trailer read, physical framing unknown |
| Native CRC | 12/12 vectors pass: four payloads, correct/bad high/bad low per payload; 48 bytes, R02 oracle agreement | Completed WRAM buffer only, not hardware transport |
| Placement | 19,057 aligned starts, no conflicts; 111 candidate padding bytes across two regions versus ~147 provisional helper bytes before guards | No proven safe cave |
All effective cartridge writes zero in the above fixtures. No SD contents decoded from a physical cartridge.

## Reproduce sector tests
Use exact above archive and emulator; see subfolder documents for timeout, cache and compatibility commands. From sector/:
    python replay_setup.py OWNER.zip /absolute/path/libsameboy.so
    python sector_replay.py OWNER.zip /absolute/path/libsameboy.so
    # Recover pinned R02 file alongside test_native_crc.py, verify hash.
    python test_native_crc.py OWNER.zip /absolute/path/libsameboy.so
Output JSON receipts are normalized; if emulator prints a trailing debugger notice, separate it from JSON. Tests supply fixture bytes, never actual cartridge IO.

## Release blockers and next physical gate
1. Complete read caller status propagation, including 0E5F and initialization failures; do not expose C400 until fresh successful verified transfer. Failure tags can still resemble valid addresses. Reuse existing FAT parser and gate.
2. Confirm exact installed Kaico board/OS archive match, real data framing and independent recoverable volatile execution mapping. Do not assume archive equality or loader recovery. Do not simply add a second hardware CRC read.
3. Qualify storage for all helpers without altering stock activation, or a demonstrably independent execution region. The original menu and live saves must remain intact.
4. Only after these gates and explicit hardware-test authorization: read an independently hashed known sector from a disposable microSD, compare complete payload, reject failure, demonstrate normal stock reboot; then list ROM files through the recovered R17 parser. No SD writes in first test.
Never install this replay or substitute official EverDrive firmware. This branch is research evidence, not an update.
