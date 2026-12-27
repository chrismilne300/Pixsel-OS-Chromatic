# CHR-R09 Kaico static pointer-dataflow research

27 December 2026. Isolated continuation of R08 receipt c36717a4c75777fe1761d880c929682ce8b8bcd6. **No physical hardware open, cartridge commands, Bluetooth pairing, firmware changes, live saves, vendor ROM execution or payload publication.** Kaico is a research target while EverDrive GB X7 is unavailable, not a replacement for X7 compatibility/recovery.

## Exact reused inputs

- R06 bounded vendor archive retrieval tools/chr_r06_kaico_inventory.py Git blob 43d821956bbd72fb7273087cdf26c7fa54f0529b; R07 static signatures tools/chr_r07_kaico_static.py blob 34561e56565d34c5cb30721948e26c228b38bdbe; R08 CFG helper tools/chr_r08_kaico_cfg.py blob 292aad53a7954515574c2e275bad255635232e5c. Verified at the R08 final repository revision.
- Vendor URL https://cdn.shopify.com/s/files/1/1018/0254/1385/files/Kaico-GB-GBC-Flash-Cart-Firmware.zip?v=1787406842. Archive 25,753 bytes SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; OS EDGB/GBOS.GB 32,768 bytes SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Bounded extraction to memory only; inventory stdout suppressed to avoid filenames/markers. Neither archive nor payload written to disk or repository.
- Decoder gbdev/gb-opcodes commit 376f61c86fdac2048f7ce5fe838ae756b306017e, Opcodes.json Git blob 6d5e4f309252ce6fa6b0716738ffdd5a1501747d. CI pins exact commit and verifies all reused blob identities.
- Nothing proves the vendor OS matches the owner's. Photo strings/versions are not a hash match. Only compare an independently available OS backup offline; don't remove, format, access live saves or install images to obtain it.

## Method and limits

R08 entry-rooted graph starts at 0100 and excludes standard header range. R09 refuses any overlapping decode. Calls and RST start separate roots with unknown pointer states; caller continuation conservatively destroys tracked pointer constants, even conditional-call continuation. JP/JR follow static targets and conditional fallthrough; returns/indirect jump/HALT/STOP/invalid/outside-image paths halt; conditional returns include fallthrough. This is a model overapproximation, no emulator, concrete CPU execution, branch outcomes, cartridge mapping, memory contents or command values.

Dataflow tracks six byte-register abstract constants B/C/D/E/H/L. Merge retains a constant only when modeled incoming states agree; unknown/unmodeled effects kill relevant or all pointer facts. Known immediate loads, copies, INC/DEC, HL auto-inc/dec, ADD HL with known pair, POP and CB operations handled conservatively. Pair-addressed memory access is resolved only when a pointer is known. RMW counts both read/write directions. LD (a16),SP separately counted as candidate wide writes. Implicit stack/control memory, arbitrary computed addresses, banking, relocation, interrupts/self-modification and real I/O not modeled. Worklist limit 2,000,000 visits; conflict fails closed.

Root ownership is a heuristic code-region partition, **not recovered function ABI**: propagation stops at other roots, shared-tail ownership marked ambiguous. SCCs are graph cycles using call-split edges (including call continuations), not measured repetition counts. Narrow structural sequence of accumulator load, immediately adjacent AND/OR/XOR/CP or BIT A, then direct conditional branch using data-dependent flags is a flag-test shape; if it branches at/before read in same SCC, a **poll-like shape**, not proven status register, loop or SD protocol. No command constants, raw disassembly, operation-site addresses, proprietary code or device command sequences exported.

## Verified local run

Python 3.12.16, exact table blob, archive and OS SHA gates PASS; [actual local receipt](../evidence/CHR-R09_KAICO_DATAFLOW_LOCAL.txt). **42 synthetic assertions passed**, covering split-byte constants, postinc, pair accesses, RMW, clobber/call, stack-relative/CB clobbers, conflicting and agreeing merges, varying-pointer loop, known-address positive detection, poll-shape positive and negative, carry-constant negative, shared-tail ambiguity, wide write and overlap refusal. All table-defined pair-addressed explicit memory operand/direction classes recognized (91 opcode/direction pairs across base/CB, including RMW directions). Direct aligned counts reconciled against R08 at all 8,192 addresses in A000–BFFF.

| Metric | Local result |
|---|---:|
| Instruction starts traversed | 19,057 |
| Entry and direct call/RST roots | 185 |
| Starts assigned pointer state | 19,057 |
| Pointer worklist visits | 19,724 |
| Merged/ambiguous ownership starts | 72 |
| SCCs (including singleton nodes) | 11,437 |
| Direct byte-read directions A000–BFFF | 13 |
| Direct byte-write directions A000–BFFF | 55 |
| Newly resolved indirect read directions A000–BFFF | 12 |
| Newly resolved indirect write directions A000–BFFF | 13 |
| Direct wide-write directions A000–BFFF | 0 |
| Unresolved pair read directions, any address | 3,294 |
| Unresolved pair write directions, any address | 1,942 |

All are static site/direction counts, **not actual transactions, timing, or physical capability**.

| Previously identified window address | Direct R/W | Resolved pointer R/W | Read/test/branch shape | Poll-like backbranch SCC | Distinct uniquely owned regions with both R/W |
|---|---:|---:|---:|---:|---:|
| A000 | 0/1 | 0/0 | 0 | 0 | 0 |
| BD00 | 0/0 | 0/0 | 0 | 0 | 0 |
| BD01 | 0/0 | 0/0 | 0 | 0 | 0 |
| BD0A | 0/0 | 0/0 | 0 | 0 | 0 |
| BE00 | 6/7 | 6/8 | 2 | 0 | 3 |
| BE80 | 2/4 | 3/5 | 2 | 2 | 3 |
| BF00 | 4/18 | 0/0 | 1 | 1 | 0 |
| BF80 | 1/18 | 0/0 | 0 | 0 | 0 |

BE00 combined 12 read and 15 write directions; 9 read and 10 write directions lie in cyclic graph components. BE80 combined 5 reads and 9 writes, with two tight read/test/backbranch SCC patterns — strongest **candidate** for targeted future status/handshake role analysis. BF00 also has one structural polling pattern; both BF00 and BF80 have one write site of ambiguous region ownership. Remaining three newly resolved indirect read directions fall elsewhere in A000–BFFF; actual semantics unknown. No X7 BD00/BD01/BD0A address resolved; given thousands of unresolved indirect directions, absence from resolved set emphatically does not prove these addresses absent in executing code.

## Proposed next bounded qualification (no hardware)

1. Resolve control/data roles using call-tail, relocation and bank/WRAM context checks and documented SD SPI semantics; continue classification without exposing unknown operation constants or command sequences.
2. Distinct adapter profiles for Kaico and EverDrive GB X7; no mapper register/unlock sequence copied solely on this evidence. Reuse R02/R06 bounded paired-read/FAT32 model only after transport and mapper control independently proven.
3. A first **proposed** offline fixture contract would require adapter identity, explicit read-only operation set, bounded reader capacity/geometry, stable repeat read/fault on inconsistency, no file writes or raw register access from generic UI. Current analysis qualifies no physical command. Do not run it on cartridge.
4. Later approved physical stage must protect verified recovery assets, obtain independent owner backup/revision confirmation and use disposable media; even control bus writes required for SD reads require separate permission. First physical evidence remains Windows endpoint enumeration only. No COM/JTAG open or flash.

## Reproduction

From repository root, workflow .github/workflows/chr-r09-kaico-dataflow.yml checks exact upstream blobs, fetches pinned decoder and reproduces the local run. No artifact/device upload. Or with separately hash-verified opcode table:

```bash
python3 tools/chr_r09_kaico_dataflow.py /path/to/Opcodes.json --selftest-only
python3 tools/chr_r09_kaico_dataflow.py /path/to/Opcodes.json
```

Only aggregate output published. Hosted result separate from local receipt. No vendor mapper protocol or actual SD read claim.

## Independent hosted confirmation

Source commit 47eb561b7c08e9ede7c1c4776302f258deed86a9; [GitHub Actions run 52145819299](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52145819299), job 161245075155 **success**. The hosted Python 3.12.3 job checked upstream Git blobs and exact opcode table commit/hash, independently re-fetched the vendor archive in memory and repeated analysis. All 15 R09_KAICO_* aggregate records, including 42-assertion pass, archive/OS hashes, counts and final non-protocol sentinel, matched local records exactly after stripping timestamps. [Hosted selected log receipt](../evidence/CHR-R09_KAICO_DATAFLOW_CI.txt). No raw code, operation-site details, proprietary payload, cartridge commands or hardware action.
