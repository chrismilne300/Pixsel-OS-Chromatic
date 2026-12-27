# CHR-R12 — Shiny Relay Wi-Fi and existing X7 SD bridge discovery

27 December 2026. Owner-supplied lead: [Reddit demonstration](https://www.reddit.com/r/ModRetroChromatic/comments/1xb0v5b/wirelessly_download_roms_over_wifi_to_the/). Read-only public-source and host fixture investigation; no physical hardware access, firmware download, installation, cartridge command, or save modification.

## Separate the demonstrated modes

- The original poster wavy_d3 (Shiny Relay fan project) shows Wi-Fi reprogramming the bundled 2 MB ModRetro Tetris cartridge following custom console firmware installation. The author explicitly says different carts need individual implementations. This is **not** reading/writing X7 or Kaico microSD. [Project site](https://shinyrelay.com/) describes USB Tetris cartridge writing, backup/restore, wireless link and hardware test claims; [documentation](https://shinyrelay.com/docs/) describes stock restoration. Neither provides our device-specific recovery qualification.
- [Follow-up by same author](https://www.reddit.com/r/ModRetroChromatic/comments/1xg4nq4/chromatic_fully_unlocked_wirelessly_download/) reports Shiny Relay 1.1.0+ can send game files over Wi-Fi to console flash, RAM, onboard microSD or Tetris cart; custom firmware and wireless updates are still physical writes. Onboard SD is not cartridge microSD. Reports in comments include instability and a problematic stock restore; these are anecdotes, but preserve the separate owner-matched recovery gate.
- The public source that matters most is **[twodayslate/shinyrelay](https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600)**, main commit f38b41dc689741e7a51eb4917077999e754c0600, explicitly titled "Add EverDrive X7 destinations to AirDrop and wireless Download". Public GitHub connector independently resolved the revision and retrieved source plus notices. It is a Shiny Relay fork; do not assume the original website's firmware contains these fork features.
- [NOTICE.md](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/NOTICE.md) blob e812717e92b56543e93dca5cc93c192a26843d27 states MCU/FPGA GPL-3.0 with component notices; LICENSES/GPL-3.0.txt blob f288702d2fa16d3cdf0035b15a9fcbc552cd88e7. ESP32Drop adapted AirDrop/AWDL 0BSD at 92bdc1221924ca522f3ccbebbd9353612ce5b2d7. Installer Apache-2.0 and numerous distinct IP/component licences. Respect corresponding source obligations and retain notices; no third-party code copied into this repository.

## Direct X7 SD filesystem — strongest next reuse path

[USB guide](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-usb.md) blob 353ec1d5250ed879aaaf09ca508ea6d796ac4ac0; [validation](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-usb-validation.md) blob ae21c9072663b72ada354e532d2717e18d5a82d8.

The existing bridge uses real GB CPU running a small WRAM program through Shiny Relay's FPGA network window; MCU forwards bounded requests over existing USB serial console (no USB mass storage). No new FPGA logic required for this X7 bridge, but compatible custom FPGA is necessary. It credits the exact TXTReaderGB b473b93 we qualified in R11, and the v1.06 OS reference at Q-Bert-Reynolds/everdrive-gb 312066ffe2c9fbaca0c6e7c190791acd75f77b20 (reference only; no proprietary OS retrieved or reconstructed). Native reader and separate writer; reader excludes sector-write opcode. Initialization still requires real cartridge control operations and cartridge restart. Do not run probe: it demands complete private SRAM captures and specifically validates Pokémon Yellow save before filesystem reads. Not a general read-only diagnostic yet, and not a first-party recovery or compatibility test.

**Third-party physical result**: validation dated 12–13 December describes user-identified X7 with GBCOS 1.06, one MBR FAT32 SDHC, 32 KiB clusters, Shiny Relay MCU 1.1.15/FPGA 18.36. It records failed incomplete earlier physical write and subsequent identical-data diagnostic failure; after queue ownership fix, three independently prepared scratch sectors verified and a new 104-byte text file created/read back; original active SD save and full 128 KiB SRAM unchanged, normal bridge exit. Prior failed journals retained, and independent non-repair filesystem checks reported no errors. No independent Pixsel hardware verification; full-size/large physical ROM upload and physical interruption not qualified. Actual test log/report trusted only as upstream-authored documentation. Our current Kaico protocol is not established and this X7 path is not applicable to it absent separate validation.

Exact source locations at this commit:

| Path | Git blob |
|---|---|
| tools/chromatic-everdrive | f0bf2b66351e94881e6928aceca6b86b63c46a87 |
| tools/everdrive_bridge.py | 4857f90f2ab72c5044332ca51e907f638e9b3512 |
| tools/everdrive_fat.py | a4f229cc0fec3b4b565c34f9fbbb4af9f1e7eddf |
| tools/everdrive_hardware_check.py | 803d36448ccb28efa5e5e6bbfeafc8677d95e7b3 |
| tools/test_everdrive.py | f7a3ec4616f98c0cffeb4718c6998a281cd46df4 |
| mcu/components/nw/cartflash/sm83/everdrive.asm | 8117a46010c19657551a42cb21c61032dbe3a388 |
| mcu/components/nw/cartflash/sm83/make_everdrive.py | f27e3f3e3b3c6b56cbb3cfa659e22b9e03fc4fb6 |
| mcu/components/nw/cartflash/host/cf_everdrive_test.c | 03b255bde90821e5b7c1a901cf7351ce3ef72077 |
| tools/test_everdrive_sm83.py | 9dc4fe041865494eb31796222f86c461b68318f6 |
| tools/test_x7_destination.py | db017b5e9e7a2e52634c97a5636c9d44ad4a6eae |
| docs/NETWORK_WINDOW.md | cc5795d80790858d58abd95a397b4bd9e63a97bf |
| docs/BUILDING.md | e5e070f98ad277944ebfe7e64a3d42e263b738b1 |

No generated SM83 binaries assembled or executed here. The original Reddit comments also point to a broader cartridge IO design: [fredemmott/chromatic-flashgbx-fpga](https://github.com/fredemmott/chromatic-flashgbx-fpga/tree/dced03649d4f5accd95847531180d1219d0ba937) tag fe-v18.14, [fredemmott/FlashGBX](https://github.com/fredemmott/FlashGBX/tree/8cc2d980e0e68cedf27c8171011442da6509a727) tag fe-5.1, [Lesserkuma/FlashGBX_LK_Firmware](https://github.com/Lesserkuma/FlashGBX_LK_Firmware/tree/5ad328bf222646f58e9f531fc52da1d89cacbf3c). GPL-3.0 license blob f288702d2fa16d3cdf0035b15a9fcbc552cd88e7 in all three. Those concern cart bus backup/flash operations, not general SD filesystem access. Reuse separately for camera extraction or cartridge tool after audit, do not substitute for the X7 filesystem bridge.

## Wireless X7 and photo relevance

[EverDrive destinations](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-destinations.md) blob 745af3a2cfe0b6a0813a1bf5978416bb8dd7579e, [AirDrop/local Wi-Fi](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/AIRDROP.md) blob 65f75b9ebd6d03650300e7e6f5d85bbcd43386c6. The fork reports simulation/build qualification only for the integrated wireless X7 flow on December 13; not flashed or tested physically. It supports SDHC/SDXC one MBR FAT32 with 512B sectors, matching FATs, existing Games and GBCSYS/SAVE directories, raw paired ROM/save payload ≤4 MiB and raw saves ≤128 KiB. Host USB supports files ≤8 MiB with other limits. No exFAT, SD v1, original EverDrive revisions, or Kaico. Existing names not replaced; journaling cannot guarantee power-loss atomicity.

AirDrop is Apple's AWDL direct Wi-Fi, not Android Quick Share, BLE or Bluetooth file transfer. Local Wi-Fi branch uses TLS and an on-device approval code; code documents one .gb/.gbc input, not image/jpeg, image/png or arbitrary phone files. Wireless Download is via site/codes. Physical X7 text file result supports a generic data path in principle. **No Pixel 7-to-Chromatic photo demonstration or image decoder** in this lead. For photo proof reuse authenticated local receive, staged length/digest and approval concepts with an explicitly original synthetic picture payload and volatile RAM only; validate network/display ownership before future SD destination. Do not upload a user's photos/saves, flash device or launch a cartridge job as part of this work. Direct Wi-Fi, Bluetooth controller and wireless-link features are separate profiles.

## Independently reproduced host evidence

Original test sources selectively copied by exact commit using the GitHub source connector, and SHA-1 Git blob-verified against all four paths above. Only this reproducibility runner (not the original code) and output are published: [runner](../tools/chr_r12_shinyrelay_reuse.py), [local receipt](../evidence/CHR-R12_SHINYRELAY_HOST_LOCAL.txt). Python 3.12.16. Run from root (network for exactly four source-text blobs, no installed package required):

```bash
python tools/chr_r12_shinyrelay_reuse.py
```

The runner fetches verified text to a temporary directory, excludes hardware imports and the real Console constructor, and runs the exact upstream unittest classes with their fake Disk/UART/Bridge and temporary synthetic journals. It does not invoke the guarded physical command-line main function. There is no direct disk/device path option. 19 of 21 tests PASS; omitted two specifically requiring external PyFatFS (not installed here, no dependency installation):

- test_everdrive.FatTests.test_create_long_names_multiple_files_and_external_reader
- test_everdrive.FatTests.test_directory_extends_and_long_filename_crosses_sectors

Covered: FAT mirror/geometry/cross-link/short-chain/path rejection; dirty flag retained; backup-label-only discrepancy; simulated commit, torn write at each transaction step, interrupted rollback, journal/card identity; mock transport identical-data diagnostic; save-capture mismatch and latest-save guard; CRC failure and unarmed commands; no write replay; readiness, frame and echoed-command pacing. These are host synthetic evidence only, no real firmware build, SameBoy program execution, serial connection, cartridge save, device write or OS download. Excluding PyFatFS tests means independent FAT parser comparison is not reproduced in this run; upstream reports those tests passed, but that is not our result.

## Decision

The user supplied a valuable lead: use existing pinned Shiny Relay X7 bridge and its safety model for future X7 adapter, and upstream phone/network receive ideas, not invent another X7 transport. Preserve R11 Petit FatFs and R02/R06/R09 fixtures for generic media verification. Separate Kaico identity/mapper/transport entirely. Current first physical stage still requires owner-matched firmware/FPGA recovery, explicit approval, disposable media and a source-specific audit of every control operation; no current permission to install or open COM5, issue mapper writes or access live saves. Shiny Relay's existing probe and update workflows do not satisfy stop-before-physical-writes.
