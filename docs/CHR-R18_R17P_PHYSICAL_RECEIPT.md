# CHR-R18 — R17P physical launch receipt (28 December 2026)

Owner photo PXL_20261228_104555294.jpg shows a ModRetro Chromatic running PIXSEL OS R17P / KAICO BOOT CHECK. Original retained privately; enlarged crop used to verify transcription. Loaded ROM digest is not independently verified on-device.

| Field | Observed | Vendor archive reference |
|---|---|---|
| WRAM | C000–C0FF | source 05C6–06C5 |
| Full CRC32 | 597D9828 | EE9F73DB |
| First 16 CRC32 | 3DE6E51B | 3DE6E51B |
| HL | 007C | not qualified |
| DE | 0008 | not qualified |
| Entry C | 00 | not qualified |
| UI | CRC DIFFERENT / INCONCLUSIVE | correct full-mismatch behavior |
| SD | MODE UNPROVEN / NO SD ACCESS | not tested |

PASS for physical ordinary-game execution and display. Matching prefix corroborates survival of the 16-byte terminal loader fingerprint, not exact code identity or controller mode. Full CRC mismatch means complete 256-byte reference is unconfirmed. CRC collisions possible; changed tail could be runtime work RAM, a distinct installed build, or a different launch path. No cartridge peripheral or serial access by this diagnostic; ordinary ROM fetch and stock launch housekeeping are distinct. No firmware or save modifications performed by the research environment. No live SD access proven.

R17P SHA-256 dd12819789e52cca93a28b84809e64c35c6e4c1c05daef3f9d0f0230c2580674. See [R17P report](CHR-R17P_KAICO_BOOT_PREFLIGHT.md). Preserve R15A and R17P. No inferred register writes or mode sequences authorized by this receipt.
