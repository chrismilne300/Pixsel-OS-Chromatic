# CHR-R75A — actual stock observation result; R75B plan

**Detection and observed stock boot/version PASS.** Real owner receipt at
2026-12-31T20:44:58.2634267Z, supplied in chat, checked using R75A's offline
classifier and exact R02 pinned hashes. One OK WinUSB link and one OK stock
composite. Exact expected ID 0x0001281b, Gowin GW5A-25, IR length 8.
Process exit 0, termination confirmed, 143 stdout characters, zero stderr.
Owner reported normal boot before and after, FPGA 18.14 both times,
empty slot throughout, no observed anomaly. No firmware file passed to
the detection procedure; no reported cartridge or SD operations.

Only report-derived and user-confirmed facts are recorded here. The full
R75A strict classifier remains HOLD for separate procedure metadata that
was not explicitly reiterated (same unit, USB unplugged at each normal
boot, normal switch power-cycle, only one scan, official pack used during
this particular run). The profile documented earlier states the usual
power source and later model, not proof of these per-run details.
No repeat scan is requested; obtain concise owner confirmation.
This is not independent flash-content verification, a board electrical
test or recovery from a non-stock SRAM config.

## R75B — active stock reload, proposal not authorized

Rechecked exact pinned v1.2.0 loader files (all Git object IDs match R70):
- main.cpp: 2fed5fb58ba1a7ffade4d0e62d3a3dc0c4464329
- gowin.cpp: 4c25190837300d599ba94ae27d250d6b6377bd45
- gwu2x_jtag.cpp: 764abad0f48c898583a580c98c4128db6ab73a76

No-file reset mode is admitted by parser, default program type becomes
WR_SRAM, Gowin constructor maps that to MEM_MODE. With no file, file
type or MCU payload, main skips the program branch. No SPI read/write,
flash mode, erase, verify or protection operations requested. The final
reset dispatch enters Gowin::reset: RELOAD then NOOP. send_command shifts
8 IR bits and clocks six cycles, but returns true without independent
acknowledgment; reset() is void and does not poll DONE. Therefore
exit zero alone does not establish that reload occurred or succeeded.
This is an active FPGA configuration restart, not passive detection.
Binary equivalence remains pinned package/version/fingerprint, not a
reproducible source build.

Proposed guarded test: stock version normal first; official battery pack
in normal condition; slot empty; exact hashes, one target/link and stock
composite, one known ID preflight; bounded one-shot no-file reload dispatch
only; record tool termination and output, plus stock USB disappearance/
reappearance if observed without unplugging, and normal version/boot before
any subsequent physical power-cycle. A missing transition or no observable
restart is inconclusive rather than a pass. Stop on unexpected output,
timeout, link, or behaviour; no retries or programming, no firmware
file. Ordinary unplugged power-cycle only if appropriate and stop if not
normal. Recovery from a damaged/nonnormal configuration is unproven.
A source-level reset path is not vendor certification or warranty
coverage. No instructions to run reset until explicit owner authorization
and a reviewed guarded test exist.

USB03–08, custom R07 loading and external flash dump/write remain HOLD.
No hardware command or source/firmware alteration was performed in this
checkpoint. Only the private evidence branch changes; raw owner receipt
and bitstreams remain private.
