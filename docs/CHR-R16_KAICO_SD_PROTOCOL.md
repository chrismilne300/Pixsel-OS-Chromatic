# CHR-R16 — exact Kaico vendor GBOS storage-path static qualification
27 December 2026 | Offline static only, no hardware command authorization

## Provenance / reproduction
Owner-provided Kaico ZIP 25,753 B SHA256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455; EDGB/GBOS.GB 32,768 B SHA256 a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Exact archived vendor reference as R14, not a readback of installed firmware. No vendor code executed, emulated, modified, or exported. Reuse R07 static blob 34561e56565d34c5cb30721948e26c228b38bdbe, R08 CFG blob 292aad53a7954515574c2e275bad255635232e5c, original previous R14 branch 8c2151fd886513c7064989ed5a2744bf42458813; gbdev/gb-opcodes@376f61c86fdac2048f7ce5fe838ae756b306017e, opcode blob 6d5e4f309252ce6fa6b0716738ffdd5a1501747d. Python 3:
```
python chr_r16_kaico_sd_evidence.py /path/to/owner.zip /path/to/previous/helpers
```
Helpers directory contains previous chr_r07_kaico_static.py, chr_r08_kaico_cfg.py and pinned Opcodes.json. All hashes and R08 synthetic self-tests pass. Entry-rooted walk 19,057 aligned starts, zero conflicts. Branch overapproximation stops outside or returns; direct store site counts are not observed execution or proof of hardware decode/dynamic bounds. Receipt CHR-R16_KAICO_SD_STATIC.txt. All addresses/code offsets hex.

## New semantic evidence
R07 only recognized byte patterns. Exact GBOS now yields:
| CPU address | Static evidence | Role/limits |
| --- | --- | --- |
| BE00 | byte write/read 03B1/03B7 and 03BF/03C2, send-only 03CA, token poll 041B, DE-based stream 0439–0447 | Strong SD SPI data-port evidence in established OS mode. Reads advance receive stream, not passive identification. |
| BF00 | read 03F5, bit-6 mask then unbounded zero retry; OS mode writes at 03EB,03FF,040D; bit-7 polls in other routes | Shared status/mode select; exact hardware decode and post-launch state unqualified. |
| BF80 | 03F1 OS control shadow write, other bank/mode writes | Shared control/bank register, no safe guessed values. |
| 0213 | direct mutable shadow stores 03AA,03E6; masking bits 0/1/2 at 03CE/03D6/03DE/03FD and restore 040B | OS-owned state INSIDE ROM-space; ordinary game mapping not established. |
| 0203 | mutable SD mode/sector addressing state, 0BD2 and 0E22 | Also OS-owned ROM-space state; not proved after handoff. |
| BE80 | distinct polling/byte exchange 04CC–0511 | Candidate host-byte link, not SD port. |
| BD00/BD01/BD0A | no aligned protocol establishing X7 equivalence | X7 source not interchangeable. |

Vendor startup 0100→0280 checks ROM-space mutable state and conditionally copies vendor bytes through cart window (02CA). Main startup 08E5→490A calls 0216→03A0 at 490B before SD initialization call 493F→0BD2; UI marker 49E6 says “init...”. This establishes OS-owned setup, not an ordinary-game ABI. No anti-clone or unlock mechanism sought or qualified.

## SD protocol correlation
03AE sends byte through BE00, calls BF00 bit-6 wait 03F5, reads BE00; 03BC exchanges without same explicit wait; 03C7 sends only. 0BD2 init uses 0975 helper; standard SD SPI identifiers CMD0, CMD8, CMD55, ACMD41, CMD58, CMD1 found. Alternate addressing in 0E22 shifts sector argument left nine before command based on 0203 flag; strongly consistent with SDSC/SDHC distinction. 0E5F ordinary-buffer read calls 0FDD and 0E22 when cached stream LBA C001-C004 differs, transfers via 022B→0430; 0E22 calls 0B0F with CMD18 identity, 0FDD uses CMD12 identity to end stream. SD Association Part 1 Physical Layer Simplified Spec v7.10 CMD18 description corroborates standard SD command role, not this cart: https://www.sdcard.org/cms/wp-content/themes/sdcard-org/dl.php?f=Part1_Physical_Layer_Simplified_Specification_Ver7.10.pdf#page=115.
0430 selects mode via 03FD and calls 0417 which polls BE00 for FE token. Loop 0442 reads twice through DE=BE00 then stores to caller HL with increments, repeats 256 iterations using zero-initialized B wrap, i.e. 512 payload bytes. Further receive reads exist, but CRC validation not established. 040B restores OS control shadow. Token poll bounded 16 bits; 03F5 readiness unbounded, so no overall safe timeout. 0E5F callsites 136D,1400,2082. New independent implementation (not vendor code) needs bounded WRAM destination, exact safe hardware ABI, read-only command whitelist, timeout, CRC/cleanup qualifications.

## Scoped graph metrics
All scopes zero conflicting starts.
| Root | Scope | Starts | Fixed cartridge store address/site counts |
| --- | --- | ---: | --- |
| 0E5F | ordinary-buffer read | 416 | BE00:2 BF00:3 BF80:3 |
| 0BD2 | SD initialization | 940 | BE00:3 BF00:1 BF80:1 |
| 0F1E | alternate cart-target transfer FORBIDDEN | 479 | AAAA:1 BE00:2 BF00:6 BF80:6 |
| 1055 | SD write FORBIDDEN | 347 | BE00:6 BF00:1 BF80:1 |
| 0515 | flash erase/program-like FORBIDDEN | 61 | A000:1 A555:2 AAAA:3 BF00:3 BF80:4 |

Ordinary read and init each have one fixed nonwindow store 03E6→0213; dynamic destination stores not proved WRAM-only. Alternate cart-target transfer calls 023D→0453→0488, writes AAAA at 0491 and changes bank/mode. SD-write root uses standard CMD25 then 024C→062B, overlapping read register addresses but entirely forbidden. Flash-like root 0515 reached via 022E uses AAAA/A555/A000 and shared BF00/BF80. Do not conflate ordinary-buffer read with cart-target ROM loading. No concrete flash sequence or mapper control values published as hardware recipe.

## Normal-game handoff and earliest blockers
5324→0240→05A7 configures mapper CPU addresses, then source 05C6 copied via 0785: exactly 256 bytes into WRAM C000 before JP C000. Static inspected first relocated straight-line stub (source 05C6–05D5): BF00/BF80 configuration writes including caller-derived configuration, then terminal absolute JP 0100. Strong evidence mapping reconfiguration occurs before ordinary game launch. Does not prove SD registers exposed or inaccessible after handoff. Two other copied WRAM stubs from 073A and 0790 are distinct flash-related paths using 0AAA/0555, excluded. Shared copy helper does not mean transition safe.
Earliest unresolved prerequisite: exact owner CPLD/BIOS profile and post-handoff peripheral decode, state and side effects. Mutable ROM-space shadow, normal-game remap, and shared control/flash register addresses invalidate simple transplant. **No passive SD probe qualified**: BE00 reads clock receive stream; BF00 observed status only in established vendor OS mode; BF80 and BE80 roles vary; BDxx X7 unrelated. Ordinary ROM may get open bus or unrelated SRAM. A matching byte is not identity proof.
Recommended: preserve no-cart/no-serial-write original diagnostic, synthetic read-only sector fixtures offline. Seek vendor documentation or independently qualified noninvasive passive stock startup/game-handoff bus trace via supported fixture, no soldering/direct speculative commands. Exact mode and read-side effects must be proved before any bounded on-cart command proposal. Future physical test requires separate authorization, spare/backed-up SD, known controls, fail-closed timeouts/recovery and media verification. No firmware deployment, physical command/probe or SD writes in this checkpoint.
