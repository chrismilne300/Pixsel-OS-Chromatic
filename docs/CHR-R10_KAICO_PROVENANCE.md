# CHR-R10 Kaico byte provenance and potential transfer/polling motifs

27 December 2026. Research only: no OS execution, firmware changes, cartridge commands, mapper writes, save access, hardware opening or payload publication. Preserve X7 as distinct target.

## Exact source

Reuse R09 graph/must-pointer analysis and R06/R07/R08 dependencies unchanged, exact blobs checked in hosted workflow:

- R06 inventory 43d821956bbd72fb7273087cdf26c7fa54f0529b; R07 static signatures 34561e56565d34c5cb30721948e26c228b38bdbe; R08 CFG 292aad53a7954515574c2e275bad255635232e5c; R09 dataflow f90c5b9b371656d999ea74fd40d353a2bab185a0. R09 hosted run 52145819299 job 161245075155.
- Vendor URL https://cdn.shopify.com/s/files/1/1018/0254/1385/files/Kaico-GB-GBC-Flash-Cart-Firmware.zip?v=1787406842; archive 25,753 bytes SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; OS EDGB/GBOS.GB 32,768 bytes SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Bounded extraction in memory only, archive filenames/markers suppressed, no raw bytes, disassembly, command constants or offsets exported. Owner OS identity unverified.
- Decoder gbdev/gb-opcodes commit 376f61c86fdac2048f7ce5fe838ae756b306017e, Opcodes.json blob 6d5e4f309252ce6fa6b0716738ffdd5a1501747d. Local download hash verified; CI pins decoder commit/blob. Analysis blob 15caa7d47a8d186af1c6ca91c9d6afe2d2fa8d81.

## Method and limits

On R09 call-split CFG, propagate narrow abstract origin facts for A/B/C/D/E/H/L and Z/C test flags, not concrete register values. Track load origin site/address/region or unresolved-address origin, generic constant origin (not value), unchanged LD copies and narrow transforms. Unknown effects, differing origins at merges and calls destroy facts; even conditional-call continuation clobbered. No memory-store state, execution, banking, WRAM relocation, interrupts, stack-pointer memory model, mapper side effects or proof of actual path. Flag provenance is structural possible test use; transformations may mathematically erase input bits. Constant-origin means a recognized constant source, **not** same constant across sites or proven control command.

Count explicit byte LD writes, copy classes, copies from resolved external addresses to other/unknown-address destinations, cyclic SCC same-component copies and auto-update pointer copies (separate counts). **Unresolved address may be another external address, not proven RAM/buffer.** Auto-update is instruction shape, not measured repeated transfer. R09 heuristic code-region ownership is not actual ABI.

Count resolved external read→flag→conditional branch and poll-like backwards edge in same SCC. Narrow exit requires branch fallthrough outside SCC. Check bounded 24-site same uniquely owned region, single-edge chain for first resolved external access before unique entry and after fallthrough; stop on unresolved pair access, branches/calls, stack ops, returns, loops or ambiguous edge/ownership. Prior-write/poll/post-read relationships are structural only; no real commands generated.

## Actual local evidence

[Local receipt](../evidence/CHR-R10_KAICO_PROVENANCE_LOCAL.txt): Python 3.12.16, exact table blob and archive/OS SHA gates PASS. **30 synthetic assertions PASS**: positive synthetic status/transfer triad, known WRAM copy, unknown-address distinction, constant-origin destruction, register copy, call/merge invalidation, BIT/carry and CP-zero exclusions, direct/pointer test use, derived-vs-copy distinction, branch/unresolved-address chain stops, cyclic auto-update copies, shared-root bidirectional copies. Actual 19,057 starts/provenance states, 19,795 worklist visits. All highlighted 61 resolved explicit byte-write directions correspond to classified LD sites (1+15+9+18+18). No synthetic value interpreted as vendor command.

| Address | Constant-origin writes | Copy from unresolved address writes | ROM-window copy / derived writes | Unknown-origin writes | Read-origin copies to unresolved address |
|---|---:|---:|---:|---:|---:|
| A000 | 1 | 0 | 0/0 | 0 | 0 |
| BE00 | 10 | 5 | 0/0 | 0 | 4 |
| BE80 | 7 | 1 | 0/0 | 1 | 1 |
| BF00 | 18 | 0 | 0/0 | 0 | 0 |
| BF80 | 7 | 2 | 4/1 | 4 | 0 |

No resolved direction at X7 references BD00/BD01/BD0A. R09's 3,294 unresolved pair-read and 1,942 unresolved pair-write directions remain a substantial caveat; no absence claim.

| Address | Cyclic copy from/to unresolved address | Auto-update copy from/to unresolved address | Unique heuristic roots with both directions | Flag branch sites / distinct read origins | Poll-like SCC / fallthrough exits |
|---|---:|---:|---:|---:|---:|
| BE00 | 2/4 | 2/4 | 0 | 4/4 | 0/0 |
| BE80 | 1/1 | 1/1 | 1 | 2/2 | 2/0 |
| BF00 | 0/0 | 0/0 | 0 | 1/1 | 1/1 |
| BF80 | 0/0 | 0/0 | 0 | 0/0 | 0/0 |

BE00 cyclic/auto-update counts independently measured, and two copy-from sites in each category not claimed identical; four copy-to sites all cyclic and auto-update. BE80 has one copy in each direction, both cyclic and auto-update, in one uniquely attributed heuristic region. BE80 has both byte-copy and flag-test evidence, weakening a status-only hypothesis. BF00's constant-origin-only resolved writes and read-test poll with structural fallthrough exit are plausible control/status characteristics, not proof. BF80 includes copies from known CPU ROM-window addresses (not verified physical ROM data) and unknown memory, so not proven control-only. No strict same-data-register prior-write/poll/post-read triad emitted among highlighted addresses. Zero proven SD command frame, sector length, chip-select, token timing, CRC, card status or mapper operation.

### Alternative explanations and next gate

These motifs also arise from flash programming/erase status, banking, graphics/data copies, mapper configuration, SRAM handshake or other cartridge control. A 512-byte SD sector reader, SPI command/response framing, busy handling, token/CRC handling and address interpretation require separate semantic evidence, not inferred from byte copies/loops. Continue semantic checks against documented protocol and function/relocation boundaries offline; never issue blind mapper operations or read mounted live saves.

Independent Kaico and X7 profiles. Reuse R02/R06 paired-read/FAT32 model only after exact adapter identity, transport, mapper semantics, recovery, and separate explicit device test approval. USB enumeration already observed is not COM open or SD access. No soldering/flash/pairing requested. No physical action needed.

## Reproduction

Workflow .github/workflows/chr-r10-kaico-provenance.yml verifies reused blobs, pins decoder, reuses in-memory archive hash gate and emits aggregate data only. Independently hash-verified opcode table from repository root:

```bash
python3 tools/chr_r10_kaico_provenance.py /path/to/Opcodes.json --selftest-only
python3 tools/chr_r10_kaico_provenance.py /path/to/Opcodes.json
```

Hosted result separate from local receipt, no binary/payload artifact retained.

## Independent hosted confirmation

Source commit 8a4fc0261abd6029e7e609230830f53da4924f84; [GitHub Actions run 52147896260](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52147896260), job 161251748956 **success**. Python 3.12.3, exact source blob and table pin gates, in-memory vendor archive re-fetch, 30 synthetic assertions and full analysis passed. All 13 R09/R10_KAICO_* aggregate records match local run exactly after stripping timestamps. [Hosted selected log receipt](../evidence/CHR-R10_KAICO_PROVENANCE_CI.txt). No payload artifact or hardware action.
