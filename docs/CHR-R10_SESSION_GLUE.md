# CHR-R10 — correlated host session and digital-hat transport

27 December 2026. Recovered exact R09 final `ff1b87501215b85dd1c632fcddcb4f95b5ac965a`. Host-only fixtures, no UART/radio/serial driver, firmware deployment, cartridge/save access or physical writes. Not a full FPGA/MCU wire co-simulation or hardware qualification.

## Dependencies

Nine blobs independently checked against R09 final revision; prior code reused unchanged.

| Path | Git blob SHA |
|---|---|
| research/chr_r04_pad/pad.c | 95c6a9bf10c26f87cb137c73aa2d09dbb032dfe2 |
| research/chr_r04_pad/pad.h | e43ad57974287f2ebaec6e88a1f7e5ebe4dce83f |
| research/chr_r05_hid/tx_policy.c | 6ac4313c68fb12bfd9ff77ccda00a0b81e260d9f |
| research/chr_r05_hid/tx_policy.h | 5850e8aa0485cfae6a5edb4a54155740198efe44 |
| research/chr_r06_telemetry/supervisor.c | 9c537648273162b778f453aa04e4a0316e756b49 |
| research/chr_r06_telemetry/supervisor.h | 4390f2fec98359442d50b3664236d2200a00c5c8 |
| research/chr_r09_bluetooth/receiver_gate.c | 388b756d148ba80dcc6a9848aa5809601555fa0a |
| research/chr_r09_bluetooth/receiver_gate.h | e38cfd9baf70d7c1656637a51487bad2d06fa28f |
| tools/chr_r09_mcu_parser_extract.py | 657c15050ae459e4da94aa25efeed7647762d424 |

Stock MCU commit `63ed3b62b16768ad2415c9e3b865b438ca40fcc6`; extractor verifies fpga_rx.c `429026fc2dd709b00ade2a3d61128fe4709b753a`, fpga_common.h `825f6d74c4f444fc98a8226941b8f0788e625a1b`, crc8_sae_j1850.c `370c565e3211c5d3632d2e4ab2140399cbb8d0f4`, crc8_sae_j1850.h `2cad40b42a9363d34f436b9f09d852813707e4a3`. Exact stock ProcessByte, ReconstructMsg, IsHeaderMarker, CRC compile unmodified; local regeneration cmp identical. Actual application dispatcher/RTOS/UART absent.

Additional exact MD dependencies: R10 md_transport.c corrected blob `f6b5d31c5d2fa0b74d23f4708492802814473b47`, md_transport.h `69df009d2e66e57ea08ec9ae7c23fecb5d79432d`; R09B md_hat.c `641b1e61decee9392cd675c81d9494477a84cd20`, md_hat.h `e04567e0135db8f4ecae6540735cbf95c19d5ff6`. Earlier md_transport.c blob `6b3e3af8ee8f2905560219d06980de2c2988bcb6` raised anonymous-enum comparison warning-as-error in initial local strict supplemental compile, corrected by Bluetooth workstream cast. Supplemental rerun strict passed on corrected blob; no enum-warning exemption remained.

## Session design and qualification boundary

- Single-owner host wrapper uses exact existing receiver gate, supervisor, TX policy and sample codec. One-shot qualification lease requires OFF receiver, independently observed exact route profile (experimental version 1, header 8F, raw address 0A, 8 request / 10 response bytes), independently verified transport drainage, parser idle and token continuity. Profile version is fixture metadata, **not a wire negotiation handshake**. Real hardware cannot assert those prerequisites yet. Lease revoked by fault/reset/stop/loss and consumed on arm attempt; prior CHR_PROOF flags still externally required. Receiver-ready and remote neutral are independent proof inputs, never inferred from successful local submissions.
- Nonzero 64-bit monotonic lifetime token maps to distinct 64-bit supervisor epoch AND ticket for one outstanding request. No epoch/ticket truncation. Failed send consumes token, no retries. Counter retained within live process object across reset/rearm/loss, never wraps. Reboot persistence absent; independently verified high-water >= current lifetime and coordinated drain mandatory. CRC not authentication.
- Serialize exact 12-byte request using stock CRC API. Actual stock parser reconstructs fixture replies. Demux exact raw address; unrelated frames passed unchanged to caller's native path. Dedicated requires v2 + exact ten bytes + mapped token/epoch/ticket + closed-menu raw word + supervisor time. Native channel-2 status not a new route sample. Dedicated open-menu faults; real independent menu/power transition interlock between samples remains a physical blocker.
- Host test observer sees actual parser pre-state/raw address, reports dedicated length/CRC error while leaving parser behavior unchanged (including stock zero-length). Native malformed traffic uses stock parser semantics; no general malformed-native safety claim. Partial-frame timeout does NOT clear stock parser buffer; rearm denied while partial; external transport drainage/idle proof mandatory. Stale continuation rejected; stale frame while OFF invalidates a just-granted lease. Accidental CRC-valid framing is not authentication.
- Active stop/fault enters DRAIN, clears pending mapping; LOST sends no output and cannot assert remote neutral. DRAIN requires local neutral acceptance plus independent remote confirmation; LOST requires independent remote confirmation. Inherited 30ms deadline/100ms sample age are hypothetical model constants, not runtime latency.

## Genuine initial hosted result

Source commit `5938286bc2143a217f186aec04af56cfdea9dfa4`; [run 52147810801](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52147810801), job 161251476316 PASS. Identical local GCC14.2 ASan/UBSan results.
- All 256 closed-menu input combinations actual stock parser → route → prior R09/R06/R05/R04 → mock 3-byte normalized report, independently checked expected bytes.
- 768 interleaved native frames: 256 v1, 256 v2 and 256 raw 8A alias. Message unchanged, pending token preserved. No stock application dispatcher/native gameplay performed.
- 12 separate fault categories: CRC corruption, zero length, oversize, short v2, wrong token, completed duplicate after held input, open-menu word, v1 using dedicated address, late reply, send failure, transport reset, active sink failure. Fresh independent lease/epoch and monotonic next token after each.
- Partial timeout retains real stock parser partial state, rearm denied, stale continuation rejected, unsolicited stale frame invalidates lease; native malformed CRC isolated; exact deadline inclusive; clock regression and peer loss; token exhaustion no wrap.
- Totals **271 samples, 768 native frames, 10 parsed fault frames, 4 malformed observations, 3 expected stock parser errors, 257 v1/795 v2 observations**; counts are not mutually exclusive fault requests. Stock sign-comparison warning tolerated, sanitizer active (leak detection disabled).

## Supplemental direct MD integration

`test_md_session.c` reuses exact parser observer/helpers from prior test; initial test still executed (explicit return 0 added, no behavioral change). Actual stock parser → correlated session → **chr_r10_tick** sink callback → exact **chr_md_send_normalized** → R09B digital-hat encoder → synchronous fixture sink. Direct chr_md_tick on embedded receiver would bypass session mapping synchronization after faults, and is not used. No HIDD or RF here.

Local corrected strict GCC14.2 ASan/UBSan test PASS; hosted supplemental source commit `51257f670565d6d97d5ffeb9a28b5f8603c551a4`, [run 52148370897](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52148370897), job 161253272790 PASS with identical counters and original initial host matrix rerun:
- 256 direction/button combinations independently checked at exact 2-byte value sink, plus two additional held-input accepted samples. Totals **258 accepted samples, 272 reports, 2 parsed faults**, map index 0/report ID 1, two value bytes, neutral **00 08**.
- Duplicate after held input drains exact null hat; partial-frame timeout clears mapped wire token and sends immediate neutral while parser remains partial; delayed continuation rejected. Sink failure clears mapped token and drain sends only neutral. Failed neutral cannot release; locally accepted neutral plus independent remote proof required. Next session uses greater token.
- No host sink return is a genuine BlueRetro receipt. The synthetic reply frames are formatted per R09 candidate, not captured simulation wires; R09 FPGA simulation evidence separate.

Hosted reproduction: `.github/workflows/chr-r10-session.yml` pins upstream, verifies prior and MD blobs, runs both sanitizer binaries. No original/generated third-party source or binaries published. Both hosted receipts are in ../evidence/CHR-R10_SESSION_CI.txt.

## Remaining gate

No production negotiation, persistent high-water store, real parser callback, reset/drain instrument, board UART timing, real independent receiver proofs, synthesis, RF/power, native gameplay/cart/OSD, official recovery exercise. No new feature retirement. Do not set physical proof flags or deploy.
