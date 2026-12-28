# CHR-R19 — SD-resident GBOS loader contract and synthetic overlay model
28 December 2026. Offline only. This work discovers a concrete loader path in the exact archived vendor ROM and implements a synthetic-only validation model. **No installable GBOS, hardware access, flash, physical SD writes, or modified vendor bytes.** No physical RAM/flash distinction or recovery guarantee inferred.

## Provenance and reproducibility
The owner-provided ZIP (25,753 bytes) SHA-256 `c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455` and 32,768-byte GBOS member SHA-256 `a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae` match the earlier R14/R16 archive. Vendor code is not included or executed. Parent branch dev/chr-r19 is based on R18; exact earlier helper blobs R07 `34561e56565d34c5cb30721948e26c228b38bdbe`, R08 `292aad53a7954515574c2e275bad255635232e5c`, gbdev/gb-opcodes revision `376f61c86fdac2048f7ce5fe838ae756b306017e` Opcodes.json blob `6d5e4f309252ce6fa6b0716738ffdd5a1501747d`. Place these three helpers in a local directory (no vendor data required by synthetic model); run:

```
python chr_r19_loader_contract.py /path/to/owner.zip /path/to/pinned/helpers
python overlay_model.py
```

Actual static R08 self-test and R19 assertions pass with 19,057 aligned starts. Receipt static-receipt.txt. Synthetic model 3 positive assertions groups and 13 rejection cases, receipt model-receipt.json.

## New static evidence
The prior R14 pattern scan missed this exact lookup representation: at source 4A67 the null-terminated internal path is slash /EDGB/ followed by padded basename `GBOS    GB` (four spaces, no dot; not conventional full 11-byte padded SFN). The startup directly passes that string to the file-open-like function. This is substantive proof of an SD-resident OS loader in the **archived code**, not a merely incidental filename.

| CPU source offsets | Finding |
|---|---|
| 0100 → 0280 → 08E5 → 490A | Startup first checks ROM-space marker 0200 and conditionally calls existing own-ROM staging routine; main startup initializes OS state and SD, filesystem. |
| 4968 → 496D | Marker 0201 tested; when zero, displays OS loading and calls 4A00. Nonzero branch skips fresh file staging. |
| 4A00 → 2246 | Passes exact path above and a zero final word flag. If open result E=F0, normalized to return zero without staging/activation. In 2246 missing-result branch reads the final word; zero skips the file creation-style path. Exact error-code interpretation and physical fallback not verified. |
| 4A2A–4A5D → 1F87 | Eight 4 KiB cart-window staging banks, 8 sectors per bank, full 32 KiB. Failure before end exits without activation; this is not rollback of prior staging writes. |
| 0267 → 029A | After all stages, copy starts from offset 0216 in first bank; next seven banks complete CPU ROM-space overlay through 7FFF. Source-side address iteration and preserved prefix proven syntactically. |
| 02C1 / 02C7 | Explicitly changes state byte 0201 to 1, initializes stack, and jumps to **08E5**, not ordinary header entry 0100. |

A static stack-delta traversal (127 pre-dispatch nodes, all reachable dispatch stack deltas -15) confirms the caller's packed flag=1 selects the ordinary buffer function 0E5F for these staged reads (2033 uses SP+21 = 6 bytes beyond original call-stack start, i.e. after return and two word arguments). The generic file-read routine can also enter special 0F1E for a different flag. The known OS loader stores data through a banked cart window A000..AFFF and copies to CPU ROM-space. It is **not** a proof of actual physical RAM versus flash or absence of persistent storage effects.

The prefix 0000..0215 is not copied in activation; it is not immutable at runtime because state byte 0201 is written. The copy's destination includes the executing loader addresses themselves. Actual read/write overlay semantics therefore matter. Replacing normal header entry with Pixsel code is insufficient: it must be entered at 08E5 and handle inherited stack, state, low-level jump vectors and mapping safely. A generic replacement may overwrite code the loader is still using. Installed Kaico revision has a matching launch prefix but divergent full checksum; no complete installed code image or physical map has been verified.

This archive includes a boot prefix and a software loader; no independently qualified complete physical BIOS/CPLD image. R18 stock menu recovery from ordinary game is not proof of recovery from an arbitrary OS overlay. No published hardware mode or register sequence.

### Callable-path boundary
Archived path lookup helper 22F8 static graph 2,627 aligned starts with no SD-write root 1055 reached. Generic file-open root 2246 static graph 6,772 aligned starts does reach that write root on some overapproximated paths. The exact OS staging open's zero flag bypasses the explicit create branch when E=F0, but does not generally make the file subsystem a proven read-only ABI. R16 ordinary buffer root 0E5F still has shared controller writes, unbounded readiness polls, unknown active mapper decode and no proven CRC validation. Do not call archived routines from deployment code or transplant low-level register sequences.

## New synthetic model
overlay_model.py operates entirely on deterministic non-executable byte patterns. It models 8 bank × 4096 bytes staged, exactly 32234 bytes copied from 0216 to 7FFF, retained prefix except explicit 0201 marker, entry 08E5. It rejects wrong entry/size/boundary/order/short staging/checksum. Every validation gate is a new conservative model requirement, not a claim that vendor enforces them. Hash and entry tests show fixtures correlate, not CPU execution of OS code. Model produces JSON receipt only, no firmware or ROM images. All input bytes are synthetic and deliberately invalid GB headers.

**Next actionable engineering:** separate native catalogue implementation from this proven logical overlay layout; qualify menu-mode ABI via vendor documentation or independently qualified noninvasive hardware evidence. Do not deploy replacement OS until physical mapping/storage semantics, recovery, and exact hardware revision are established and the user explicitly approves a test. No ordinary diagnostic rename or speculative firmware install.
