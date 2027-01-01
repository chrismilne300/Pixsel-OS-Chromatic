# CHR-R92 · Pixsel OS Cartridge Manager for EverDrive GB X7

1 January 2027. Based on CHR-R91 at `17a1308f4957aeaf152dd62e0dbfc3486948d490`. [Manager source and Windows instructions](../../tools/cartridge_manager/README.md) · [Native integration](../../tools/cartridge_manager/native/UPSTREAM.md)

## Result

The first user path is an original cartridge backup on PC, followed by a create-only copy to an X7 microSD through a reader. The same manager can extract a matched game, save and any clock file from the mounted card. The optional original-cartridge USB reader is a protocol client. The X7 USB bridge and the X7 wireless receive worker target a different firmware family. They are separate backends. No single combined firmware image is ready. No device, physical card, user ROM or user save was used.

## Reuse decisions

- [Pixsel R12](../../docs/CHR-R12_SHINYRELAY_X7_REUSE.md) identified the exact X7 bridge and its restrictions. [R41](../chr-r41/README.md) described a different internal storage target. [R91](../chr-r91/README.md) identified the rewritable cartridge boundary. Neither the ordinary Kaico boot result nor that editor is evidence of X7 microSD operations. Existing menu and stock/diagnostic builds are untouched.
- [ChroMagician](https://github.com/cursedtoast2/ChroMagician/tree/7e3dbe92aacd030a811f2343c350ef73949ded7d) and [Magic Trick](https://github.com/agentichunter-blip/magic-trick/blob/bbab276c8df6b7d6fb0e0475df7c9a875bffd595/mcu/main/pc_backup.c) use GPLv3. Pixsel implements the backup-only protocol in Python to share the card manager and avoid requiring a second desktop UI. Only synthetic transcripts were exercised. A first-party image and the full firmware suite are not bundled.
- [Shiny Relay fork](https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600) supplies the externally loaded FAT32 planner, session backup and journal for USB. It also supplies the actual C controller, filesystem and PSRAM adapter used by the on-device test. The user's installed firmware is not inferred. [Upstream physical validation](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-usb-validation.md) concerns a small file. [Integrated wireless](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-destinations.md) is separately experimental. Pinned dependencies remain external. Keep applicable GPLv3 and component notices.
- [X7 capacities](https://krikzz.com/our-products/cartridges/edgbx7.html), [Pan Docs headers](https://gbdev.io/pandocs/The_Cartridge_Header.html), [v1.06 path observations](https://github.com/Q-Bert-Reynolds/everdrive-gb/blob/312066ffe2c9fbaca0c6e7c190791acd75f77b20/notes/PATHS.md) and [EverDrive save transfer guidance](https://www.epilogue.co/support/cartridges/everdrive-saves) inform the shared stem and size rules. These are references only. No proprietary OS, assets or commercial game data included.

## Reproduction and evidence

Use Python 3.10+ from `tools/cartridge_manager` and a separate checkout of the pinned Shiny Relay revision. The last two commands also need a GNU C11 compiler and libcrypto development files. No serial device is used by the tests.

```sh
export PIXSEL_SHINY_TOOLS=/absolute/path/to/shinyrelay/tools
python3 -B manager.py self-test
python3 -B -m unittest discover -s . -v
PIXSEL_SHINY_FULL=1 python3 -B -m unittest -v test_shiny.TransferTests.test_upstream_journal_apply_readback_download
python3 -B native/verify_upstream.py /absolute/path/to/shinyrelay
python3 -B native/test_worker.py /absolute/path/to/shinyrelay
```

| Evidence | Tested result |
| --- | --- |
| [Offline check](evidence/offline.txt) | Temporary file round trip and duplicate protection |
| [Python tests](evidence/python-tests.txt) | 43 passed with pinned upstream dependencies, including synthetic original backup through both PC-to-X7 routes and back, save protection, corruption handling, rollback limits, and Windows publication calls mocked |
| [Full payload](evidence/full-test.txt) | Separate repeat with 8 MiB generated MBC5 ROM and 32 KiB raw save through the USB model |
| [Native controller](evidence/native.txt) | 20 cases, comprising eight upstream baselines and twelve Pixsel cases. Paired 32 KiB and 2 MiB game images, 32 KiB saves, collision preservation, explicit refusals and fault injection |
| [Generated worker](evidence/worker.txt) | Seven cases including a 1 MiB game and 32 KiB save. The generated worker body was compiled with the actual upstream controller and firmware FatFs. Networking, task deletion, cartridge and storage were simulated |

The injected fault messages are expected. The tests require the specified stop or recovery state. The 8 MiB USB test has a different data path from the 4 MiB combined wireless limit. Existing SD files can be stale relative to active SRAM. The desktop path never attempts to restore to the original cartridge. No conversion of real-time-clock data or emulator save states. Firmware drift, controller failure and live power interruption are outside this model.

## Next verification

Use a disposable X7 card, a known homebrew game and test save. First verify the desktop copy after eject and reinsert, then the game menu and in-game continue on the X7. After an intentional save change, use the X7's normal save completion process and verify the archived files. Check the Windows driver and physical recovery requirements separately before any direct bridge operation. No device testing, installation or programming is authorised by this source checkpoint. Kaico remains a separate storage driver task. Removing the new tools and research directories reverts this source-only change.
