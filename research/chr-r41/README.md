# CHR-R41 — Magic Trick beta.40 reuse checkpoint
2026-12-29. Parent CHR-R40 commit 92342ade9d286b586bf3d270d1bf69c811efec0e. R37C remains preserved; no new hardware ROM, no physical device contact, firmware flashing or save/card modification.

## Pinned upstream
Magic Trick v1.0.0-beta.40 installer, commit `9dc18ecb9a589351354b14075f31cc36bcf046de`, MCU beta.23. Exact source object manifests and commands in wireless, sd and integration folders. https://github.com/agentichunter-blip/magic-trick/tree/9dc18ecb9a589351354b14075f31cc36bcf046de. Root GPL-3.0; individual third-party contributions have distinct terms; no wholesale vendoring, binaries, artwork/game downloads. References and locally authored test fixtures only.

## Reuse findings
- Wireless: existing WifiTarget and server API /session, /list, /file, /checksum; no-overwrite transactional PUT. Station-mode ESP32 HTTP (not Bluetooth or hotspot); plaintext local HTTP, trusted local network only. Service needs custom MCU/FPGA and is incompatible with stock firmware as-is.
- Storage: SDCard_MountPhysical uses the Chromatic internal SDMMC socket, not a flash cartridge. The /cart VFS is the Magic Trick proprietary NOR directory, not FAT32. Generic maintenance/cart operations can write mapper or flash control even when reading; do not execute on Kaico. Keep R40's FAT32 parser and stock-derived controller work; a revision-qualified Kaico-specific sector provider remains necessary.
- Media: exact upstream converter generates 128x92 RGB565 CMAR v2 (23,568 bytes), matching game filename mirrored under CHROMAGIC/ART. Reuse for Magic Trick backend; native GBC Pixsel menu still requires its own compact tile/card-art renderer/format. Custom file names staged locally, not game-header rewriting. No downloaded artwork.
- Firmware: six core images, five fit; static ring, no physical SD core loading qualified. Recovery requires first private stock backup and official updater after Magic Trick recovery, not an erase. Stock video and native gameplay must be preserved. Bluetooth and BlueRetro remain independent CHR-R09/R24 work; no Magic Trick BT/HID implementation recovered.
- Preserve future Pixsel Link/Google Drive, camera extraction, infrared, wireless printing, photo management, EverBoy integration, and Shiny Relay workflows. Reuse existing app.

## Executed evidence (host only)
| Area | Result |
|---|---|
| Exact upstream wifi_file_store, wifi_network, wifi_credentials | 3 suites passed; file-store ASan/UBSan pass (leak detection disabled due sandbox) |
| Exact upstream cart_banks, cart_mapper, sd_mount | 3 suites passed (mocked, including virtual-store formatting policy) |
| Exact upstream core_switch | PASS |
| Exact upstream installer safety subset | 13/13 passed (mocked programmer) |
| Read-only client mock | 4/4, 7 synthetic HTTP calls |
| Media/filename fixture | 29/29, exact upstream converter and FolderTarget, synthetic PNG and temporary host folder |
| Upload/readback mock | 8/8, 25 synthetic HTTP calls, two files totaling 56,336 bytes; custom title, actual converted synthetic PNG, CRC readback, duplicate/no-overwrite, simulated conflict, wrong CRC rejected |

No real network or phone connection, cartridge access, physical SD or flash writes occurred. Transport upload tests mutate only Python dictionaries. No authenticated storage session on real device. Full R40 integrated native repeatability still incomplete. Host results are not beta40 hardware qualification or proof of direct Kaico transfer. Pillow 13 emits upstream getdata deprecation warning; conversion currently passes.

## Reproduction
Obtain exact upstream checkout locally. With Python and Pillow, run `python media/test_media.py /path/to/upstream/installer/library.py` and `python media/test_transfer.py /path/to/upstream/installer/library.py`; each checks exact Git blob SHA before extracting original definitions. No networking, device APIs or third-party imagery. Wireless script expects exact upstream test/stub paths and three file-store files copied to its working directory, including installer/library.py adjacent to fixture; see wireless/WIRELESS.md, run_host_tests.sh and raw logs. SD and integration reports include exact source lines, checksums and commands.

## Next gated action
1. Recover or independently qualify exact Kaico stock OS-mode transition and SD controller protocol. No generic NOR probe, guessed register writes or official EverDrive binary on clone. R40 stack remains candidate.
2. Prepare read-only marker reference from backed-up known-good card (8 GB), compare exact sector 0/BPB and fresh names; physically run only after controller entry/exit and no-persistent-write side effects are reviewed. Need absent-media negative and fresh name after PC-only authorized marker change/power-cycle to exclude cache.
3. Once read path proven, separately approve disposable-card transfer testing with unique original homebrew payload, no overwrite, readback and stock-menu launch. Stock Chromatic has no qualified MCU route from Wi-Fi to Kaico. Keep custom-MCU Magic Trick endpoint separate and opt-in; user has not authorized installing it.
