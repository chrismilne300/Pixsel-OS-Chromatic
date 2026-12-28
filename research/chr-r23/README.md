# CHR-R23 — Native cover art and SD-path consolidation
Base: 4c5bff9c60665f96285d13e715898cccd4f9e308 (CHR-R22).
Status: standalone art encoder + CGB renderer proven; physical SD listing and integrated browser not proven.

## Artwork
Recover and reuse Pocket Milo's exact converter, assembler, and SameBoy library. See art/README.md. PXA1 is 1288 bytes; 64x72, 72 native background tiles, six four-color palettes (UI reserves two), CRC32 payload. Host tests: five valid classes deterministic, 75 malformed variants rejected. Native CPU fixture is separate from SD driver and catalogue: uploads a validated embedded payload to VRAM and CGB palettes; no device or executable output. Actual 160x144 SameBoy frame saved at 3x scale (CHR-R23_Cover_SameBoy.png, SHA256 afa8e803e837dbdde23523681ba41cfc3f98235c2a53dcb895ea6270d071c846). All 4608 cover pixels match host decode within one channel value (RGB555 rounding). Original supplied Milo logo served as art fixture, not a game cover scan. Native VRAM budget coexistence, in-device PXA validation and file lookup unqualified.

Reproduce with owner-supplied Milo image and exact assembler/library from prior project:
    python art/pxa.py encode OWNER_MILO.png milo.pxa
    python art/native_preview.py LIBSAMEBOY.so POCKET_MILO_UI07Z/assembler.py milo.pxa frame.png art/pxa.py
Receipt in art/receipt.json. Use private local work folder. No ROM images exported.

Proposed: optional same-directory sidecar keyed by complete filename incl extension e.g. Example.gb.pxa. Never modify ROM, save or original art. Existing directory parser's LFN/8.3 handling must be qualified before final naming contract. Preserve full-width text-only browsing and use missing/corrupt placeholder or return to text view. Render only selected cover, not every cover at once. No automatic external artwork downloads or publishing of protected scans. Full-size optional preview is a later design, not implemented.

## SD path
- Storage: compact candidate mapped in inert SameBoy callbacks; 21/21 prior lower-transfer scenarios plus 12/12 CRC scenarios replayed separately. 61 helper bytes + 48 CRC =109, reduction 38 bytes. Two candidate padding bytes remain, placement not physically qualified.
- Caller: 18 actual CPU calls (9 baseline + 9 guarded). Original stop failure could continue and report success. Candidate rejects it; original copy failure could leave advanced cursor; candidate invalidates cursor. Additional 15 OOL bytes.
- Early init: 10 actual CPU calls (5 baseline + 5 guarded); repeated init stop error and first clock timeout now abort in fixture, clean path reaches 0C1B. Additional 22 OOL bytes. Other 13 CALL 021F paths remain unguarded.
- Combined current provisional helper total 146 bytes vs 111 candidate bytes before any additional guards/integration. Independent fixtures, not a composed release. Real command transport/CRC framing, full init, caller and stock consumers, installed revision, loader mapping/recovery still open. No physical device writes.

Next gate remains independently verified known-sector return from Kaico, followed by recovered FAT listing. Then optional read-only cover sidecar support. Do not install any replay as firmware. Stock Chromatic/Kaico and live saves unchanged.
