# CHR-R24 — App-prepared game names, artwork and SD command compaction
Base: CHR-R23 62ff87c57f2729971dcc542d6fef0ac9a2d7096c. Date 2026-12-28.
No physical writes, firmware image, Android install, or device transfer.

## User-approved workflow
Reuse Pixsel Link / Shiny Relay where qualified. Phone app: choose owned ROM, enter friendly display name, select or omit owned cover, preview native title and thumbnail, choose destination, review, transfer. App automatically converts artwork using R23 PXA1 (1288 bytes). Original ROM, filename and saves separate from display metadata. Full Unicode label preserved on phone; current native font needs explicit 1–32 supported uppercase glyphs, accent folding or user-entered alternative. No silent truncation. Edit metadata later without re-sending ROM once receiver and alias binding qualified. This is not an installed app.

## Measured evidence
- preflight/ reuses R23 encoder; tests owner UI07Z 262144-byte ROM SHA256 391b22495d0921bd0f84b14b1622f1ba7a474ff8361dfc9b6e984c3dbceb7127 and owner Milo art SHA256 fd2cd4f73c4ac9efc16bf90abddd8a57a28de9dc1029ebd2bc6621523878d5e7. Deterministic prep, custom title edits preserve ROM/path/cover bytes, optional cover and explicit Unicode projection; 14 negative cases rejected. Proposed path not actual device directory or alias.
- link/ exact R12 Shiny Relay sender reused, strict 8 prechecks and 6 TLS loopbacks. Missing digest now rejected in fixture. Existing receiver has no title/cover/folder protocol. Pixsel Link and EverBoy sources recovered; preserve existing protocols/prefs.
- Composed loopback actual owner ROM: exact R12 mock initially rejected 256 KiB due 32 KiB fixture limit. Expanded only local mock ceiling to 4 MiB, then exact basename and SHA256 received; cover, custom title and destination folder not transmitted. No actual receiver capacity or durable write claim.
- catalogue/ PXM1 host C adapter/Python codec: original R17 56 regression assertions plus 672 sanitizer-enabled aggregate assertions, 23 lookup cases. 16-byte header, 48-byte record, actual same-directory short alias + size + title, whole-manifest CRC. PFF payload read/seek disabled, bytes injected into host callback, no native rendering or launch authority. Reject duplicate keys, faults, wrong scope and epoch. Host SHA separate, same-size replacement must invalidate metadata. Art lookup separate; no guessed SFN.
- sd/ transport-tail variant 93 bytes vs 132; full 124 vs 410 gives 286 contiguous candidate bytes at 09F1–0B0E. Each variant 36 actual CPU tests (18 baseline+18 repaired). Stock CRC7 and ABI retained; immediate failure on timeout at ten former unchecked 021F contexts. R08 static graph no aligned direct interior references, not proof of placement. Independent variants, do not add savings. Remaining caller carry clobber, three init 021F, separate 0B0F unchecked path, real SD framing, physical mapping and recovery unresolved.

## Reproduce
Use R23 art/pxa.py on PYTHONPATH and exact owner fixtures:
    PYTHONPATH=/path/to/r23/art python preflight/test_prepare_game.py OWNER.gbc OWNER.png
    PYTHONPATH=/path/to/r23/art:/path/to/r24/link python preflight/test_prepare_loopback.py OWNER.gbc OWNER.png /path/to/chr_r12_shinyrelay_tls_host.py /path/to/chromatic_airdrop.py
Each agent's subdirectory README has source pins and commands. Only local workspace/loopback/emulator.

## Next gate
Compose compact command/guards, qualify safe placement and physical known-sector read, then actual catalogue. Only after approved recovery/read gates: separately qualify receiver staging, explicit destination/alias ownership, independent hashes for every member, durable readback, metadata-last commit and no silent overwrite. No manual artwork conversion required by user. No live saves modified.
