# CHR-R25 — Remaining initialization command/byte carry guards
Status: isolated on actual SameBoy CPU with pinned owner archive; no full initialization, physical access, firmware image, or complete placement claim.

## Inputs and reuse
Source archive SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455. ROM member EDGB/GBOS.GB SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Recovered Pocket Milo SameBoy library SHA256 314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c.
- R22 timeout source SHA256 a741dd9311c7b716185da7f07d51178b31971a12f69197ee398e028123f51227. Reuse token_helper_replay.py and r22_repair_replay.py from research/chr-r22/timeout/, inherited by R24.
- R24 full_command_replay.py SHA256 496ba523354e87e1ffefe01438e831a616ab1f775ba32411de362aa455856f1d, research/chr-r24/sd/ at 268aa50df360454fdc6ba293df75b73febeb7f5d. Its existing 124-byte compact command executes in each fixture command case.
- R23 early init guard separately qualified C0D; R25 does not retest that site or compose complete initialization sequence.

## Problem and repair
All ten original 0975 call sites discard carry with ADD SP,+5 before interpreting E. Since compact 0975 sets carry only on transport failure (E=FF), never on valid raw D3, carry must be read before stack cleanup, not inferred from E.

Nine init callers 0C3A, 0C91, 0CB6, 0CF7, 0D49, 0D66, 0D96, 0DBB, 0DE2 reuse two shared helper postludes (saved BC and non-saved). The postludes first test carry, clean the five argument bytes and optional saved BC. Success preserves E, publishes the response into the original local, and reconstructs flags and HL (including LD HL,SP+0 flag semantics at stack boundary). Failure does not publish local response, normalizes E=D3 and jumps existing init epilogue E1F. Compact command already cleaned mode; no additional cleanup is needed there.

Retry call 10CE has a one-byte caller local and loop continuation at 10AD; direct postlude tests carry before stack cleanup. Success follows original retry path without altered registers or flags. Failure removes original arg and local bytes and returns E=D3 immediately to 1096's caller rather than retrying.

Direct 021F dummy clock sites 0C4A, 0D0F, 0D1E have tiny separate postludes. INC SP and POP BC preserve returned carry, which is checked before original increment/store. The two D0F/D1E failures follow the stock cleanup entry once to close explicitly active mode before E=D3 and E1F. No physical stream reset claimed.

Total out-of-line helper bytes 101, with in-place CALL/JP substitutions and padded overwritten postlude bytes. Synthetic fixture addresses 7100–719F not physical placements. R23 provisional 146 + R25 101 =247 arithmetic may fit 286 reclaimed bytes from R24, before any further guards and placement overhead; this is not a qualified allocation.

## Tests
Run locally:
    python guard_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR R24_SD_DIR

98 actual CPU trials (49 baseline using R24 compact command+R22 bounded bytes, 49 guarded).
26 paired healthy cases (two for each of 13 sites, E=0 and raw E=D3; latter exercises local SP CFFF boundary). Exact prior success states match PC, stack, AF, BC, HL, E, all frame bytes, TX bytes and counts, RX/status count and cleanup count. All healthy nine-byte command packets independently CRC7 checked.
23 paired timeout cases (first transfer at 13 sites, ninth transfer at 10 command sites). Unchecked paths reach original continuation despite failure, guarded paths return D3 through balanced original caller frame, no partial local publish, no following TX or RX. 65536 status polls on failing TX; earlier successful TX count retained. D0F/D1E guarded failures cleanup once. 1064 attempted cartridge writes blocked across all tests; zero effective. CPU execution uses read callback limited to archived routine ranges and proposed in-memory guard snippets; test starts at each original CALL with faithful local/argument/saved register layout. Stop when reaching original immediate continuation or synthetic caller return. This is not a whole initialization program trace: selected local stack values and command argument fixtures are controlled, subsequent success body/other register semantics not covered, and 0B0F's separate byte paths remain open.

Receipt guard_receipt.json is JSON normalized from runtime stdout; trailing SameBoy notice preserved in guard_stdout_tail.txt. No device, SD file, live save, or firmware writes. No hardware output.
