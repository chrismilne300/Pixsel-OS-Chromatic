# CHR-R08 — Atomic FPGA telemetry, memory instrumentation and Kaico CFG

27 December 2026. Isolated research branch `dev/chr-r08`, exact parent R07 receipt `81dcfa922a0ee503ba3f49652173126905b17401`. No physical operations, firmware uploads, cart access, save changes, pairing or deployment. No stock release/master promotion. Prior recovered research remains in history; all future wireless transfers, Google Drive, camera/photo management, infrared, printing and EverBoy work retained.

## 1. Actual full-monitor RTL experiment — PASS (bounded simulation)

Research commit `3eda952fec126ca39194d411ad504572c1edbf5e`, [run 52143192149](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52143192149), job 161236688986, Verilator 5.020. Official FPGA commit `a01aa375147943cbcd4a41f41585220d55e0c28a` and actual source blob gates:

| Module | Git blob |
|---|---|
| system_monitor.sv | 3a4dd41a200936095a87cae98665438868d4e175 |
| system_monitor_arbiter.sv | de4a2d39ed870c1e7b474e4b76ed6398b589442e |
| uart_packet_wrapper_tx.sv | 40677fef1372b75ba68034b07539af037b975e1e |
| uart_packet_wrapper_rx.sv | aca2dbc69b297b19164e48c824f6ae6c737f9db6 |

Generator verifies and transforms exactly two disposable module copies. Original arbiter and RX reused unchanged. Expose internal acceptance predicate of TX (not a new public command); capture 14-bit button word on accepted channel-2 transaction, both payload bytes from same register, retain through completion/reset. No additional queue or protocol fields. All tests compare stock/candidate complete monitor instances, real arbiter and request decoder, original TX wrapper logic, synthetic parallel-UART backpressure and driven physical-button input ports. No hierarchical force. CRC checker is a testbench polynomial implementation; actual MCU CRC source was exercised in R07, not recompiled in R08. Closed and open menu paths tested. Full deterministic test (7,000 mixed-input cycles plus setup/stall/request cycles):

- 74 corresponding completed frames, 48 channel-2 frames (3 closed / 45 open), 26 other frames byte identical, every observed TX valid/menu state cadence equal, 148 CRC checks pass.
- All 48 candidate button responses match the 14-bit acceptance snapshot. 41 stock/candidate payload differences under deliberately changing inputs, not 41 proven hardware errors.
- Deterministic stock torn witness: starts 0x0200, physical model moves through 0x0308 after upper byte; stock serializes 0x0208, candidate 0x0200; both valid CRC. Snapshot is coherent but may be stale by reception.
- Two accepted closed-menu requests during simulated transmitter busy produced a single response in both instances. Four valid RX requests total, one coalesced request. **Atomicity does not establish correlation, freshness, release delivery or 1:1 reply semantics.** R06 supervisor's route/atomic/power proof gates still cannot be asserted for hardware.
- Limit: Verilator 2-state, unconnected unused ports in testbench (PINMISSING warnings), existing width warnings and synthetic byte clock/busy, no physical UART bit timing, complete top-level mapping, clock-domain/timing/synthesis, SRAM/logic fit, FPGA programmer, native gameplay or UVC. Shown control cadence is only for exercised inputs/outputs. Reset at start; reset mid-frame and sleep transitions still need coverage. No bitstream produced. The candidate is a research correction, not yet a production change.

Source-read guard for next stage: RX wrapper above exposes only 7-bit address, 80-bit rolling data and valid (not payload length). RX_ADDR masks address bit 7; RX_DATA shifts bytes and tests count < 2, so count 0 still consumes a byte. RX_COUNT is 8 bits and has no 10-byte maximum guard in this module. These are source observations, not malformed-frame hardware tests. Before introducing dedicated traffic, qualify exact raw address, bounded exact length and CRC together (do not infer length from rolling data), and ensure malformed/aliased requests cannot select a new operation. No existing control address repurposed here.

Next: define correlated one-in-flight dedicated telemetry route with explicit request identity, response/timeout/drain semantics, preserve OSD events and native inputs; integrate the existing R06 fail-neutral supervisor only after proof. Verify adversarial simultaneous menu transitions, stale/duplicate responses, session reset, backpressure and power interruptions with original MCU parser and full RTL, then inspect synthesis separately (Gowin environment not qualified). No Bluetooth activation.

## 2. Kaico conservative entry-rooted static analysis — PASS (not a protocol)

Research commit `f940c55081e1079739e3621f5b9b3f00467dfa56`, [run 52143407363](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52143407363), job 161237390421. Reused R06 vendor archive retrieval and R07 signatures. Archive 25,753 bytes SHA256 `c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455`; EDGB/GBOS.GB 32,768 bytes SHA256 `a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae`. Owner photo shows KY Technology, CPLD, BIOS, OS versions 1, GBC, assembly date 16.12.2016; identity of that OS and actual PCB still unverified.

Decoder table gbdev/gb-opcodes commit `376f61c86fdac2048f7ce5fe838ae756b306017e`, Opcodes.json blob `6d5e4f309252ce6fa6b0716738ffdd5a1501747d`; validated all base and CB lengths, handled CB prefix as 2 bytes. Traverse entry 0100, skip 0104–014F header, follow static direct jumps/calls/RST and both conditional paths, stop on returns, indirect jumps, HALT/STOP, illegal/truncated/outside instructions. Calls conservatively include fallthrough; no actual execution or proof of reachability under real runtime. No bank-switch/WRAM relocation semantics; ROM bytes may contain embedded data. Detect overlapping starts; ambiguous hits excluded, descendants remain speculative. Self-tests passed for jump-over-data, call/conditional paths, overlap, truncation and indirect stop.

19,057 instruction starts, 27,773 distinct marked bytes, zero conflicting starts in this traversal. Raw and aligned direct access counts:

| Absolute address | Aligned read | Aligned write | Aligned pointer load | Raw read | Raw write |
|---|---:|---:|---:|---:|---:|
| A000 | 0 | 1 | 14 | 2 | 1 |
| BD00 | 0 | 0 | 0 | 0 | 0 |
| BD01 | 0 | 0 | 0 | 0 | 0 |
| BD0A | 0 | 0 | 0 | 0 | 0 |
| BE00 | 6 | 7 | 3 | 6 | 7 |
| BE80 | 2 | 4 | 2 | 2 | 4 |
| BF00 | 4 | 18 | 0 | 7 | 21 |
| BF80 | 1 | 18 | 0 | 1 | 25 |

These are static code shapes, not verified mapper registers. Pointer-based/computed accesses can be missed; direct writes can perform unknown operations. No bus instructions generated for physical device; no unlock values or register sequence published. No firmware, save, game or raw disassembly payload extracted/published. Continue from function/dataflow and documented SD SPI semantics, not blind X7 commands. Recover exact backup of owner's OS if already independently available, compare hash offline; do not ask to overwrite or format card, install Kaico archive, launch a new game or use existing live save. Kaico and X7 separate adapters behind R02/R06 paired-read/FAT32 model. A read-only filesystem diagnostic may still require mapper control writes; those would be a separate expressly approved stage on disposable media after command semantics and recovery are qualified. First physical diagnostic remains enumeration-only, already observed COM5 / camera / GWU2X. No COM open (R03/R04 DTR/RTS reset/boot risk).

## 3. ESP32 runtime memory problem — source budget and screening probe

R07 link-only BLE candidate 873,920 bytes, 174,656 factory app bytes spare; static DRAM 119,440 used / 5,140 remainder; IRAM 101,766 / 29,306. Static linker headroom is NOT runtime heap. R08 does not change allocation strategy, stack sizes, LVGL pool, partition, Bluetooth settings or actual runtime.

Source `ModRetro/oss-chromatic-console-mcu@63ed3b62b16768ad2415c9e3b865b438ca40fcc6`, main/main.c blob `01fe261264593787292a12a12e3188f90b9be2db` lines 45–48, 112, 255, 259, 302, 340, 355:

| Stock allocation | Declared bytes |
|---|---:|
| FPGA TX task stack | 8,192 |
| FPGA RX task stack | 8,192 |
| LVGL timer task stack | 8,192 |
| Power manager task stack | 4,096 |
| Four explicit task stacks total | 28,672 |
| FreeRTOS timer stack configuration | 4,096 |
| Static DMA display buffer (160x144 RGB565) | 46,080 |

The four stacks exclude TCBs, other task stacks, kernel allocations, BLE task stacks, runtime decoder/LVGL allocations and fragmentation; do not add task requests directly to linker static DRAM as if equivalent accounting. SDK defaults blob `7a4e1bd481283925e53a2eaec567bc68a0e947e2`. Keep DMA buffer lifetime and native gameplay. No arbitrary stack reductions. Two stock task creates pass NULL handle out-pointers (LVGL and power manager); future separately authorized instrumentation must retain stable correct handles and ensure valid lifetime, no task lookup guesses.

ESP-IDF v5.3 `e0991facf5ecb362af6aac1fae972139eb38d2e4`: heap_caps API blob `e875e4badd087943e9c202769ebd1e2591bdc1b0`, multi_heap header `20e1ba977e6a2654c6405b4ceab007d711b1ca61`, tasks.c `2482826674e825b115876f62cfa921b59c7f406c`, Xtensa portmacro.h `109bea6d28b49c017dce4f90bbe5d05867821496` (portSTACK_TYPE uint8_t; probe asserts sizeof StackType_t = 1; high-water mark in bytes for this target). LVGL managed 8.4.0 exact R07 component hash retained.

Added `research/chr_r08_memory`:
- Uncalled link-only probe: heap_caps_get_info for internal 8-bit and internal DMA, current/largest/minimum for each; LVGL allocator total/free/largest/peak-used; watermarks of caller-provided four handles. No logging, RF, file, USB serial or GPIO, no task creation, outputs to caller-owned record. Only call from LVGL owner after initialization and with stable handles, in a future approved experiment. Snapshots are sequential (not simultaneous); capability subsets overlap, never sum them; regional minimum-free sum may not reflect one instantaneous global minimum. Probe does not independently verify task identities, time or workload, nor sample Bluetooth task watermarks.
- Host screen gate: complete ordered seven phases; nonzero explicit externally approved floors for free/largest/minimum, LVGL free/largest and each stack; reject missing, reordered, invalid/inconsistent data or low floor. Positive/negative fixtures only; 111 assertions passed local ASan/UBSan (leak detection disabled, no heap allocations in generic gate). Synthetic threshold numbers NEVER actual recommendations. A caller could fabricate phase/approval flags; gate is only one screening predicate, not proof of device qualification.
- Measurements planned at boot, menu stress, gameplay + UVC, before and after BLE startup, connected workload, teardown. Repeated samples and independently measured worst-case allocation sizes/cadence, fragmentation, error counters, per-task lifetime minimum (including new BLE/SDK tasks), latency, native OSD and gameplay, RF/power/thermal and repeat start/stop needed; maintain run IDs/timestamps and genuine workload evidence. Heap minima are lifetime, not reset unless explicitly controlled; LVGL largest block needs sampling during workload. Choose floors from measured worst-case allocation and reserve plus owner-authorized risk plan, not from linker remainder. Stock and candidate must both pass the same workload; repeated cycles and long soak. No physical measurement yet.
- Reproduce synthetic tests: `cc -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined -g research/chr_r08_memory/{memory_gate,test_memory}.c -o /tmp/chr-r08-mem && ASAN_OPTIONS=detect_leaks=0 /tmp/chr-r08-mem`.

Hosted link-only research commit `873cda23d46ac9d8cdc62928e52ab664e3800c15`, [run 52143939440](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52143939440), job 161239078642. Hosted workflow completed successfully; synthetic gate repeated 111 checks PASS. Actual ESP32 target compile/link exit 0; both roots present and no direct caller found in disassembly. This does NOT imply runtime execution or safety. Derivation script gates exact R07 build script SHA256 `a17feb1d80d596754acb14f543acbbf01fa2acb996e9399a15f4287d40f793e9`, reuses protected R07 compile/link/partition/assets tests and adds two link-only root symbols with direct-call audit. R07 IDF docker digest `sha256:89df2532b2f5df278a8cca6a06358f6e615628aabeb0f7e639e27646a23208d7`, candidate component manager (see R07) and original lock/content gates. No upload or hardware.

| Matched BLE link-only measurement | R07 | R08 |
|---|---:|---:|
| Actual app bytes | 873,920 | 874,192 |
| Factory partition remaining | 174,656 | 174,384 |
| Static DRAM used / remaining | 119,440 / 5,140 | 119,440 / 5,140 |
| Static IRAM used / remaining | 101,766 / 29,306 | 101,802 / 29,270 |

Net 272 app bytes, 36 additional static IRAM bytes, no measured static DRAM increase. Neither root invoked, so dynamic overhead and runtime stack cost remain unmeasured. App SHA256 `976ec573c44aa40b0579c3ee098c03d89133bb711000e8f159d26df097067af2`. Both original lock and LVGL content gates passed before/after; unchanged partition SHA256 as in R07, tracked diff matches exact R07 list, assertions enabled. All 23 linked image maps reconstructed with combined raw set SHA256 `892a49b513627d8a62b964d10f83360f3832d9f8bdd15e7b3e71c6f6f9fb44b3`; this is linked byte integrity, not a fresh full-render run. Link-only probe not deployed. Same historical candidate component manager caveats as R07; SDK constraint check disabled only in disposable environment; no claim of byte-equivalence with official recovery.

## 4. Gates to first active diagnostic remain closed

Preserve official published recovery assets verified in R04, not the differing source-built image. Exact board/recovery/NVS handling remains unqualified; do not run updater, change drivers or install firmware. Original reported FW 4.6 / MCU 0.13.8 / FPGA 18.14 and Windows VID/PID 374E:0101 with MI_02 COM5 and MI_00 UVC, GWU2X 33AA:0120 evidence carried forward. Do not open COM/JTAG or pair hardware. No physical test requested for this checkpoint. Unmodified BlueRetro as HID host remains first Bluetooth goal; native controller/keyboard input is separate subsequent host-direction research. Retain Pixsel Link PAD/BlueRetro evidence, R04 input and R05 tx policy, R06 supervisor, R02/R06 filesystem model, R07 actual LVGL evidence rather than rebuilding them.

R09 priority: qualify dedicated correlated atomic telemetry + fail-neutral semantics without altering existing OSD/gameplay; characterize repeatable baseline/candidate memory and real command semantics in offline/host models, including authentic Kaico revision check if owner has existing backup. No physical writes unless separately authorized, only after protected original recovery, cart/save safety, and all operational constraints are satisfied.

See [CI evidence excerpts](../evidence/CHR-R08_CI_EXCERPTS.txt) and original hosted logs. No deployable binary or proprietary OS payload.
