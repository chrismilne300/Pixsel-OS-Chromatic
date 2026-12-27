# CHR-R09 correlated snapshot candidate — hosted RTL PASS, no physical access

27 December 2026. No device, port, RF, cartridge/save access, FPGA programming, bitstream or firmware deployment. Not an official ModRetro command or production interface.

## Exact source and route selection

FPGA commit `a01aa375147943cbcd4a41f41585220d55e0c28a`; exact Git blobs monitor `3a4dd41a200936095a87cae98665438868d4e175`, arbiter `de4a2d39ed870c1e7b474e4b76ed6398b589442e`, TX `40677fef1372b75ba68034b07539af037b975e1e`, RX `aca2dbc69b297b19164e48c824f6ae6c737f9db6`. Generator gates all four and reuses R08's verified transform, not a reconstructed implementation.

MCU commit `63ed3b62b16768ad2415c9e3b865b438ca40fcc6`; main/fpga_tx.c `31fbc20a6e14b282a2a46d357e7dd039cc194873`, main/fpga_rx.c `429026fc2dd709b00ade2a3d61128fe4709b753a`, main/fpga_common.h `825f6d74c4f444fc98a8226941b8f0788e625a1b`. Actual v2 payload limit 10 bytes, complete frame max 14 bytes; header 8F. Stock TX enum has no 0A; monitor RX controls are 02,04,05,06,09,0B,0C,0D,0E, TX channels 0..9. MCU RX has no 0A dispatch. Candidate 0A unused in these exact revisions, not established across all releases.

## Candidate contract (offline only)

Stock CRC algorithm initial FF, polynomial 1D, no final XOR. Request address 0A, exactly eight payload bytes: nonzero 64-bit monotonically increasing big-endian opaque transport token. Response address 0A, exactly ten payload bytes: same token then acceptance-time 14-bit physical button/status word, zero-extended to 16 bits big endian. Fits actual stock v2 buffer, but stock MCU does not consume this command. R08 channel-2 atomic correction unchanged; existing channel-2 coalescing remains unmodified.

- Strict raw wire address, original declared length, stock CRC-valid flag, nonzero incrementing token required. Stock RX additionally exports raw address and declared count; reset clears metadata/valid; existing control decode still masks address and follows stock count semantics. New validation only protects new route.
- One dedicated mailbox captures token and full button word at accepted CRC-valid request, retains through TX completion; one pulse to arbiter, never level-valid pending. Busy requests silently drop, not coalesced or overwritten. Duplicate/older token after completion silently rejected. On reset, mailbox and dedicated queue bit cleared along with token high-water. Reset not a session handshake.
- Arbiter adds one channel, wraps through original ten whenever dedicated queue bit absent. Schedule can differ when active, after inserting extra slot. Dormant equality is bounded evidence only; no full hardware/gameplay/formal-equivalence claim.
- Host must send one outstanding request, no retries/reuse, map opaque token to R06 supervisor epoch/ticket, invalidate and drain upon reset/session loss/fault and fail neutral on timeout, mismatch, unsolicited frame or menu state. FPGA high-water resets on reset; host token reuse across MCU reboot and delayed stale traffic still unqualified. No truncation/cast of epoch/ticket. R06 proof flags remain closed pending full route negotiation/reset/integration/receiver fail-neutral proof. CRC is not authentication.
- Stock zero-length still consumes one byte, declared 255 consumes 255, malformed frame can occupy parser; new command cannot select mailbox on length mismatch. Truncated streams, arbitrary resynchronization/accidental CRC-valid corruption, timeout policy, partially transmitted frame reset, and stock existing malformed control routes remain blockers. A successful reset of queued request does not prove bus drain or remote neutral.

## Genuine test results

Exact research commit `83ad465e914ba1f3ab262cb0e1fb03cd2f87dc4c`. Hosted Verilator job 161244805625, run [52145737467](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52145737467), conclusion success.

| Measurement | Observed |
|---|---:|
| Accepted dedicated requests | 5 |
| Matching token/atomic snapshot responses | 4 |
| Queued request intentionally aborted by reset | 1 |
| Rejected requests | 12 |
| Other native channel frames | 136 |
| Candidate response CRC checks | 140 |
| Identical dormant TX bytes (including wake) versus R08 | 597 |
| Identical dormant TX-valid/byte cadence cycles | 9,544 |
| Observed native OSD channel bitmask | 3FC (2..9) |

Rejections: raw 8A alias to low seven bits 0A, declared lengths 7/9/0/11/255, corrupt CRC, zero ticket, busy distinct and duplicate ticket, completed duplicate and old ticket. Closed-menu stale-word witness deliberately changes A/B before TX while first accepted payload remains 0200; subsequent accepted payload 020C. Reset while transmitter blocked aborts queued request without new reply. Open-OSD sample reports open-menu state; native OSD channel presence verified under interleaving. Stock native menu state matches R08 throughout exercised test. Dedicated busy drop is intentional; no production guarantee for service latency or delivery. Responses are simulated, not actual hardware transactions.

## Reproduction and limits

Run workflow `.github/workflows/chr-r09-telemetry.yml`. `tools/chr_r09_telemetry_generate.py` gates original exact four blobs, runs R08 generator and adds dedicated RX metadata/arbiter/monitor changes; R08 TX wrapper/CRC unchanged. `research/chr_r09_telemetry/tb.sv` uses actual two monitor instances and original-derived RTL; independent frame CRC/token/snapshot checks. Original/generated third-party source and simulation binaries are scratch only, not published.

Verilator two-state, warnings for omitted pins and existing/inherited widths; synthetic parallel-byte UART wires/clock/busy. No physical UART bit timing, CDC/metastability, synthesis, FPGA resource fit, power/real battery, gameplay, USB/UVC, physical cart or RF qualification. No partially transmitted reset or truncated stream test. Actual MCU parser/receiver integration and genuine unmodified BlueRetro test remain separate. Never deploy this candidate without stock recovery, native gameplay and cart/save safety qualifications.
