# CHR-R21 — Recovered Kaico OS read ABI

28 December 2026. Offline static analysis of original owner-provided ZIP. No device access, binary output, firmware changes or vendor code copied into Pixsel.

Reproduction: python chr_r21_kaico_read_contract.py /path/to/owner.zip /path/to/pinned-R07-R08-helpers

ZIP SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; member SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. R07/R08 and opcode table Git blob pins are validated in the script. 19,057 entry-rooted starts and zero conflicts.

## Existing ordinary read contract

Archival 0E5F direct caller sites 136D, 1400, 2082. Logical arguments inferred from caller construction and stack-relative references: 32-bit little-endian sector index, 16-bit destination, 16-bit count; E result, AF/BC/DE/HL conservatively clobbered. Local nominal stack minimum entry-10 bytes excluding callees; normal local return SP entry+2 only assuming balanced callees. Exact startup/controller state, addressing mode and physical mapping not qualified. Original routines depend on mutable mode/shadow state and WRAM next-sector cursor; R20 synthetic initialization cannot substitute for this. No buffer bounds demonstrated.

Count mismatch: low-level 0430 consumes only low 8 bits (0 runs 256 sectors), whereas 0E5F advances full 16-bit count. Examples: count 0 => 256 iterations, cursor advance 0; count 257 => 1 iteration, cursor advance 257. Nominal count/512-byte loop established syntactically, not physical reads. No software CRC comparison after payload loop. Separate 03F5 ready poll lacks deadline; 0FDD stop helper does not check or propagate command completion status.

## Proven static fault: token timeout consumes return word

0417 pushes BC once; success skips first POP then restores BC and returns. Timeout after 65,536 register-loop iterations invokes a cleanup routine, pops BC and sets error, falls into a second POP BC, then RET. Static local stack CFG finds both exits from same RET at 042F, SP relative to entry +2 and +4. Original return word consumed as BC on timeout; RET to unrelated stack word. The ordinary-buffer caller after 043F has no conditional E status check before data copying; nominal epilogue assigns E=0. Wrapper observing final status cannot prevent control-flow failure.

Parent independently executed exact archived helper in inert SameBoy with token arrivals 1,17,65536 (PC C100, SP D000, BC 1234) vs missing token after 65536 polls (PC C200, SP D002, BC C100, E=211; two attempted writes suppressed). Parent token fixture receipt is dynamic proof, not this static script. No physical cartridge claim.

## Proven static fault: cache commits key before lower read

131D/1373 wrappers equal-key route returns E=0 without read. Miss path commits four-byte key before dispatch, immediately returns lower read status without invalidating failed key. Repeating same key after ordinary returned failure can report success with stale data, so cannot provide independent sector pair. Parent independently executed both in inert SameBoy: injected initial failure E=211, repeated request E=0 without read; unchanged 512-byte stale buffer. Parent cache fixture receipt is independent dynamic evidence.

## Footprint excludes generic retained-prefix calls

| Root | Aligned starts | Instruction bytes | Inside loader overwrite 0216-7FFF | Preserved prefix bytes |
|---|---:|---:|---:|---:|
| Ordinary read 0E5F | 416 | 655 | 655 | 0 |
| Literal sector cache 131D | 474 | 741 | 741 | 0 |
| Relative sector cache 1373 | 525 | 804 | 804 | 0 |
| Stream stop 0FDD | 194 | 314 | 314 | 0 |

Exact archived read path has no dependency instructions in original preserved prefix. Generic overlay cannot assume old routines callable; physical memory mapping remains unknown. No retention or transplantation of protected vendor code proposed.

## Decision

Reject direct archive routine as safe adapter; evidence now identifies specific timeout/control-flow, stale cache and cleanup defects, not merely missing hardware evidence. Keep R16/R17/R19/R20 filesystem, tests, catalogue, independent sector verifier and metadata allowlist. Remaining narrow gap is permissioned independently qualified physical sector provider with exact installed revision, known mapping/state, bounded deadlines/cleanup, independent reads, no failed-key cache success, integrity checks and proven stock recovery. Seek existing compatible implementations/vendor specifications first. Do not rename test ROM or execute arbitrary OS override. No hardware or SD writes.
