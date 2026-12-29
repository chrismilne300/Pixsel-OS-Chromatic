# R49 — existing GB Operator route checked
Date: 2026-12-29. No live USB session, commands, cartridge access or firmware updates.

The owner already has a GB Operator. The earlier Playback integrity-check failure and 32 KiB capture are not authenticated NOR backups. Investigated documented operator interface instead of attempting an undocumented command or rewriting a driver.

## Primary vendor evidence
- https://www.epilogue.co/developers — SDK requires GB Operator app firmware 10.1.0+; staged distribution. Owner's installed revision not known; no update authorized.
- https://www.epilogue.co/developers/core-concepts — reads are game/save operations, sessions keep cartridge powered. This does not establish a safe raw cartridge-bus mode.
- https://www.epilogue.co/developers/wire-protocol — ROM/save range offsets refer to the respective game/save sizes; 512-byte aligned transport packets are not SD card sectors. Range CRC is CRC32 for the selected ROM/save range, not SD wire CRC16.
- https://www.epilogue.co/support/troubleshooting/upload-grayed-out — SD loaders not supported for homebrew upload; not a path to running a menu replacement on these carts.
- https://www.epilogue.co/support/hardware/flashcart-support — distinguishes support for rewritable carts from unsupported cases and invites support requests.

## Exact source revision
Repository https://github.com/epilogue-co/operator-sdk-js at commit 48e2cea41be3fe10586a4f66b71117d61a9e8db4 (package 0.3.0).
Retrieved source directly from that revision:
| File | Git blob |
|---|---|
| src/protocol.ts | 1738512ea65b7eacd0f63caa4cac72df06c281b0 |
| src/operator.ts | 89f1995ad76865de1da79078dab8bd80e5a0374a |
| src/index.ts | 871e9d1af8c5a67da9f9e41bf8f5f43847b28ec2 |
| src/transport.ts | 757e69f6621c9f05083a6b0312609c08e70ad39c |
| package.json | 02a9075a94752a6808b6b13d2fac9a3bab09dd7b |

Protocol enum (lines 33–54) exposes ROM and save read/CRC, save/RTC writes, peripheral and session functions. No arbitrary cart-bus read/write, SD bus or execute-GB instruction operation in the published SDK. operator.ts lines 522–582 pass byte offset/length through the ROM range commands, with cart ROM/save sizes. The raw packet transport is not an authorization to guess opcodes or bypass firmware validation. Undocumented capabilities cannot be ruled out, but no supported path established.

## Decision
Do not attempt another Playback backup, special raw commands, flashcart detection, game upload, mapper tricks or GB Operator firmware update merely to reach the SD controller. Existing supported SDK cannot be used as the missing Kaico sector transport. There is a potential independent recovery use if vendor confirms exact Kaico board support: immutable stock NOR reads with independently verified offsets and repeat hashes. No such vendor confirmation currently present.

Vendor questions (draft only, not sent):
1. Does GB Operator support complete read-only recovery/dumping of the 2023 KY Technology/Kaico Flashmaster Pro (GAME BOY PRO MAX board, Altera MAX II EPM240, ST M29W640FT), including boot menu region?
2. Is there an explicitly supported non-programming way to acquire the ROM and exact cartridge register map or SD access from this board? Which commands may change cartridge mode or persistent state?
3. If not, can the vendor provide exact recovery procedure/compatible board documentation and confirm write inhibit?

Source-level observations only; no new hardware result or user file transmitted.
