# R36 — passive cache scope and limits

Evidence: owner capture SHA-256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd; R35 qualified native scanner replay; user R35C hardware photograph with PXR17P.GB and PXR35C.GB.

## Exact metadata bounds (native replay and stock instruction trace)

| WRAM range | Meaning |
|---|---|
| C136–C139 | LE32 last requested directory sector LBA; tag can be set before a failed read, so may be stale |
| C13A–C13D | LE32 relative FAT cache sector tag |
| C142–C145 | LE32 root directory start LBA |
| C157–C158 | LE16 directory record count, cap 1024 |
| C159 | root directory indicator set to 1 for root scan |
| C15A–C15B | directory sector pointer, expected D6A2 |
| C15C–C15D | FAT sector pointer, expected D4A2 |
| C15E–C15F | locator table pointer, expected C4A2 |
| C4A2–D4A1 | 4096 bytes, 1024 LE32 locators |
| D4A2–D6A1 | 512-byte FAT sector cache (cluster chain, not filenames) |
| D6A2–D8A1 | 512-byte directory sector cache, only 16 FAT directory slots |

Owner native scan entry 1892. Count zero at 189C–18A2; increment and cap at 1AC8–1AE2. Locator assembly at 19A4–19B4 (LBA shift left four) and 1A14–1A5B (count stride four plus slot index). Locator first LFN selection at 1A5D–1A90, fallback SFN locator 1AAD–1AC7. Scanner loops 16 slots, each 32 bytes at 1AE5–1B12. Deleted, dot/directory-up, hidden, volume-label filtering affects count; subdirectories included. Reaches cap cleanly, so count does not prove total directory records. Error D3 can leave a partial count; pointer/count checks are necessary but not sufficient freshness evidence. Full locators contain sectors/slots but no name text. The stock display materializes one temporary E5-byte record at 6D97–6D9B, renders 12-item page one by one and frees at 6FFC–7000; allocator residue is not a qualified additional filename cache. 

The R35 replay verifies a first-LFN locator at sector slot 5 for PIXSEL LAB.GBC (SFN slot 6), and first-LFN slot 17 for LAST HOME.GB (sector-relative slot 1). Results: 6 executions (2 emulator CPU models × 3 fixtures), including 2 controlled D3 error tests with partial count = 3; those are native software-only tests and do not test SD hardware. The physical photograph only validates the two observed cached aliases and execution on Kaico/Chromatic.

## Recommended next passive diagnostic

Read exact expected pointers before touching WRAM; guard count <= 1024. Read current bank D000+ without changing SVBK; prior R35 physical result supports this active-bank approach. No standard CRT before reading residue. Find locators whose LBA matches C136..C139 and slot is within 0..15. Validate only real nondeleted/nonvolume/nonhidden GB/GBC SFNs; count and locator agreement merely strengthens cache consistency. A same-sector LFN requires contiguous ordinal sequence N|0x40 .. 1, attribute 0x0F, type 0, cluster word 0, and common checksum matching rotated/additive checksum of the 11-byte SFN alias. Decode UTF16LE carefully; do not report an incomplete or malformed chain as complete. Without all slots, fall back to the observed alias labeled as such, or unresolved. One cache sector limits valid name reconstruction to at most 16 directory slots; LFNs and SFN share the limit. First LFN in a different sector is not recoverable. No proven additional sector/filename cache; the remainder of locator table cannot produce a full name list. 

Prior launch can touch directory/save/config paths; stale tag, changed card, reboot with no SD and preserved code, and inconsistent metadata can all mislead. A second independent hardware test may deliberately place one unique known long-name test and one short-name homebrew in the same directory/cache-sector as the diagnostic, compare stock menu and cache viewer, then test a >16-slot directory for documented omissions. Never call this live SD access. Direct reads of fresh sectors need a separately qualified hardware path. No physical access or writes performed by this audit.
