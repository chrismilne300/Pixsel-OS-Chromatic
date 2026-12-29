# CHR-R47 – Stock-mode startup and reset boundary

2026-12-29. Based on dev/chr-r32 commit 7564294b44b74b950ea6af5bc7cb1ed51452a553. Scope: exact owner capture static control flow, new bounded native reset/launch-prefix replay, audit of previous receipts. No physical cartridge or device I/O, no firmware or ROM output, no device writes. Owner 32 KiB capture SHA256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd still has the GB Operator integrity warning. No complete independent hardware recovery image established.

## What enables stock SD mode

Cold/warm startup and overlay activation both converge at 4B34. 4B35 calls 4B78. Within this routine, 4B79 calls 0216 (vector to 03A0). That actual helper stores a selector at BF00, value at BF80, then reflects it at logical ROM-shadow 0213 and returns. It runs before disk initialization (4BAD calls 1017), followed by FAT initialization (4BC6 calls 1505). Both lower calls have checked return paths. This is the exact entry used by the captured *stock map*, not by a normal loaded game. It does not determine physical CPLD decode or prove those same addresses remain registers in game mode.

New recursive direct-flow audit using the R37 disassembler resolves 18,665 distinct instructions. Exact inbound direct edges include:

| Target | Inbound source(s) |
|---|---|
| Stock boot 0280 | 0000, 0100, 039D |
| Stock SD entry 0216 | 4B79 |
| Low enable 03A0 | 0216 |
| Disk init 1017 | 4BAD |
| FAT init 1505 | 4BC6 |
| SD reset helper 14BA | 1043, 5504 |
| Game handoff 0240 | 557E |
| Lower handoff 05A7 | 0240 |

Only direct transfer out of cartridge ROM in this captured stock graph is 05CE->C000; no reachable JP HL. The dynamically executed WRAM trampoline from 05D1–06D0 performs the game mode change and transfers at C00D to game 0100. The physically observed R17 256-byte WRAM CRC matched the owner capture, but that only corroborates that fragment. Ordinary homebrew sees its own mapped code at game 0100 (and cannot assume stock 0216 etc.). Stock warm reset from 0000/0100/039D proves no physical cart reentry. The 039D direct reset belongs to stock-local monitor dispatcher, already unqualified and containing arbitrary memory writes; do not send monitor commands.

## New finding: reset result ignored during launch

The captured game-launch function 54F9 calls helper 14BA with argument 0 at 5504. The callee skips its command path when argument=0 and C129=0; otherwise attempts up to two calls to 0DBB (command 40, argument zero). This is an SD reset-shaped helper, not a qualified CMD12 stop or controller-release procedure. For modeled command return E=01 it succeeds, otherwise returns C0 after exhausting attempts. At 5507 the caller adjusts stack, then loads the pointer at D97C/D97D. At 550C E is unconditionally overwritten. There is no conditional check before the overwrite; therefore a failed reset does not prevent continuation into launch. Do not infer a clean SD release or safe reentry from stock normal game launch.

A bounded new native test reuses R43 ctypes callback binding definitions from exact Git blob 965eb8422c1849dc9cd79491a8f711b6281ffeae. New SameBoy build recovered by R47 integration team: SameBoy 1.0.5 archive SHA256 acf9b3438f656090af1157b827a7812d90d16f4a1afbe38382f15308563289aa (nested Pocket Milo UI08E), rebuilt libsameboy.so SHA256 b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245, build command `gcc -shared -fPIC -O2 -DGB_INTERNAL -DGB_VERSION='"1.0.5"' Core/*.c -lm`. No original firmware mounted in an actual emulator mapper; exact owner code supplied through read callbacks, blocked aperture writes/reads. 0DBB is intercepted before the low-level SD helper body; command and argument shape verified at stack without dispatch. Launch prefix also intercepts 73F8 and 084C (presentation calls). Tests stop at 550D before any later game setup or handoff. **18/18 cases passed, 1,054 native instruction steps and 24 intercepted command calls** (nine cases per DMG-B and CGB-E). All actual external access counts are zero. The reset helper's actual code returns either 00 or C0; launch prefix demonstrably discards both statuses. No new native low-level controller status or hardware communication result inferred.

## Previous and new evidence scope

Prior native R43 entry replay 8 cases (642,866 instructions) and stock Load Only dispatcher 22 cases (3,934 instructions) audited from exact prior receipts, not rerun by this subtask. Cold mirror/overlay paths are not safe execution gates; they involve unknown storage planes. Both Load Only and Load And Start call same programming loader; no approved read-only code execution from the game map. See R43/R44.

Next physical evidence would require read-only passive observation of a stock transaction or vendor-qualified exact mapper/controller mode and exit procedure with independent recovery. The user has not supplied hardware access to this workspace; no actual sectors read. Until the mode decode and release are qualified, do not activate unknown mapper controls, debug protocol, stock override, or game-mode probes.

## Reproduce

Recover exact R37/entry/d_source.py, R43/entry/entry_replay_receipt.json, R43/entry/load_only_receipt.json, R43/entry/entry_replay_new_lib.py to prior/ from pinned base commit. Their blob IDs are asserted in scripts. Execute with Python 3 (no optimization):

```sh
python entry_audit.py '/path/to/owner_capture.gb' > receipt.json
python reset_boundary.py '/path/to/owner_capture.gb' '/path/to/pinned/libsameboy.so' > reset.raw
python -c 'import json,pathlib; p=pathlib.Path("reset.raw"); print(json.dumps(json.JSONDecoder().raw_decode(p.read_text())[0],indent=2))' > reset_receipt.json
```

Receipts contain metadata only. No owner binary, emulator binary, or proprietary C translation is redistributed.
