# CHR-R20 — Overlay fetch liveness and recovery boundary

28 December 2026. Offline analysis of the owner-provided Kaico archive. This is not a hardware profile or installation/recovery procedure. No firmware was altered or executed; no device was contacted. Exact physical memory type, mapping, persistence and reversibility remain unqualified.

## Reproducibility

Archive Kaico-GB-GBC-Flash-Cart-Firmware.zip, SHA-256 `c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455`; member EDGB/GBOS.GB, 32768 bytes, SHA-256 `a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae`. Script verifies the same R07 helper Git blob `34561e56565d34c5cb30721948e26c228b38bdbe`, R08 helper blob `292aad53a7954515574c2e275bad255635232e5c` and gbdev/gb-opcodes Opcodes.json blob `6d5e4f309252ce6fa6b0716738ffdd5a1501747d` (revision `376f61c86fdac2048f7ce5fe838ae756b306017e`) as R19.

```
python chr_r20_staging_static.py /path/to/owner.zip /path/to/pinned/helpers
```

Actual receipt: static-receipt.txt; R08 self-test passed; 19,057 aligned starts, zero conflicting starts. The model examines 48 synthetic single-byte mutation locations; no binary image is generated.

## Two distinct bank loops

* Initial bootstrap 028F..0297 tests marker 0200, optionally invokes 02CA..0306. This routine has 30 aligned starts and copies every logical CPU address 0000..7FFF (32768 bytes) into eight 4096-byte cartridge-window staging banks numbered 18..1F. It changes mapping before and after copy and writes marker 0200. It does **not** constitute proof of a persistent backup or a physical bootstrap ROM dump.
* R19 SD loader stages file in eight cartridge-window banks numbered 08..0F through ordinary buffer-read path. These numbered bank sets are disjoint in software. Physical non-aliasing is unproved.
* Activation 029A..02C9 moves 32234 bytes into CPU address range 0216..7FFF; it sets marker 0201 separately and jumps to 08E5. Logical window use differs from separately observed flash erase/program-shaped routines. In bootstrap/activation copy loops there are no explicit flash unlock-style command sequences or completion polls. This suggests a distinct writable plane but does not prove SRAM, PSRAM, volatility or safe remapping. The actual controller could implement the logical addresses differently.

## Self-overwrite hazard — quantitative static model

Activation occupies 48 bytes (029A..02C9). The synthetic schedule follows instruction lengths and original loop conditions; marks destination bytes as written and checks each subsequent instruction-fetch byte address. It does not execute archived code or emulate a cart.

| Hypothesis or metric | Model result |
|---|---:|
| Bytes copied on original control flow | 32,234 |
| Replacement byte locations examined within activation | 48 |
| Coherent read/write plane: changed byte has future fetch | 35 |
| Entire live-overwritten interval | 02A7..02C9 |
| First affected instruction fetch | 02AC |
| Completed stores before first possible code-fetch hazard | 151 |
| Stores before first potential next-bank setup hazard | 3,562 |
| Separate fetch/write plane, assuming fetch isolation throughout copy | 0 |

A conservative host layout check should reject differences to any of the 35 live bytes for an overlay using the same loader. This is necessary under the coherent-plane hypothesis, not sufficient for deployment and not an instruction to construct/use an override. No exact full installed cart ROM, qualified ABI or independent fetch plane evidence. The model assumes continuation of original instruction flow and does not predict execution of arbitrary replacement code.

Further evidence: post-activation startup, conditional branch 499E..49B7, checks one byte in activation's destination operand, can rewrite four operand bytes (02A0, 02A1, 02A3, 02A4), then recalls activation. Archived code thus expects runtime mutable logical ROM-space in some configurations; no reason to equate it with ordinary fixed Game Boy ROM. Arbitrary replacement entry must not accidentally enter the compatibility branch.

## Critical recovery finding: marker-clear route is NOT safe reset

A separate path 026A -> 0767 is reachable from conditional internal logic at 48A4. It clears both marker bytes, updates other low-ROM state, then copies 256 bytes from source 0790 into WRAM C000 and transfers execution there. Static traversal from source 0790 separately decodes operations shaped like flash erase/programming, including four absolute low-ROM erase-target stores, followed by a byte-program-shaped loop across 32768 bytes with readiness polling. It finally transfers to header entry 0100.

This is static detection of write/erase-shaped code, **not verified actual flash commands or physical flash operation**. No hardware register values or command recipe provided. It is compelling evidence that an apparently harmless marker-clear route may have persistent consequences. Exclude 026A/0767 and its copied stub from all read-only diagnostics and proposed recovery; separately identified 0515 erase root is likewise excluded.

Explicit absolute-store sites for two markers in entry-rooted scan:

| State address | Source-offset sites |
|---|---|
| 0200 | 02FF, 0769 |
| 0201 | 02C1, 076C |

Only explicit absolute stores counted; indirect stores can exist. No independently established hardware reset value, nonvolatile behavior, or volatile snapshot recovery. Stock menu return after ordinary launched ROM (R18 owner observation) does not establish recovery after arbitrary OS override. Removing candidate file and power-cycling is **not established recovery** after failed/changed override. Manufacturer-backed mapping, reset and recovery documentation or independently qualified no-write evidence is required. Physical overlay deployment remains blocked.

## Read-only SD boundary

R16/R19 ordinary buffer root 0E5F has 416 aligned starts and reaches neither known erase root 0515 nor SD write root 1055. This does not qualify a read-only physical provider; controller state stores and unbounded readiness waits remain. Installed cart's exact revision is unverified. Generic file-open has write-capable static graph. No callable hardware SD implementation authorized. Keep catalogue/FAT32 parser behind a fail-closed boundary; validate via host fixtures/simulated sectors. Continue seeking exact cart map, permissible read-only entry and manufacturer-backed recovery before hardware override.
