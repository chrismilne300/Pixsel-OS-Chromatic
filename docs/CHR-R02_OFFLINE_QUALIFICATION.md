# CHR-R02 — host-only qualification and hardware gate
Date: 2026-12-27 | Pixsel Studios | Development only

Parent: `dev/chr-r01` commit `a7bd6aad3bb3e96e0d0399585c0c087d283956e2`.
Protected starting main: `c5cf97a1909414f126b4b939b4aa2e342fd6caac` (policy-protected; no claim GitHub branch protection is enabled).
This checkpoint adds research only. No physical device operation, SD access, radio, flashing, save access, or external project edits.

## Recovered source and evidence
All pins below are repository branch commit SHAs resolved from the branches API, or the pinned revision used in CHR-R01. Git blob IDs identify particular file content.

| Project | Revision | Reuse disposition |
| --- | --- | --- |
| EverDrive driver (untoxa/VGM_player) | d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff | `src/gb/everdrivex/diskio.c` blob 9bebdc173c953fc6964418a775b402cb0c93ed52; `spi.c` 5c6afd97e889bb8e78e28c69488590604b2074fc; `include/gb/everdrivex/spi.h` f9ecaf7f8a47c35603886fdaa453783d888cee7e; register header f61b23a7b3b569237e3ef3588d74bbd32ceb32f4. Reuse command/register architecture and Petit FatFs direction, not uncorrected caching. |
| My Little Pocket Milo | 7dfeb8534f0aa369d6c0624c08c81186c76889eb | Found actual recovery branch. `docs/REQUIREMENTS_REGISTER.md` 3a27bb5f8f15c7e741f83f397ae740be4f80de20; UI07K roadmap 287c84334e674369d0d722bbc32217bd5beb84f4; wired regression `checkpoints/UI07K/regression_source/wired/wired_test.c` d1a289ca83dfa88c200a3922e922105e69e5f052; UI07R README d2040d22fe218a0fe28ce9feecb8a60da7d3cff3. |
| Pixsel Link Lab18N | 160356304831a9fb02246b905ebb27b399f21332 | `lab18n/README.md` a2bdfd3749fb3efc79cc72636fc5e6c1ee727076; host probe and six unit tests freshly rerun, see receipt. No radio test. |
| Pixsel Link Lab23 approved bridge | c313b8f6292d1e4c66eb1b5669a1db74e14ef4f4 | `lab23bridge/README.md` 9056e6b909a7a6d114b484bffaef7b9249eb6086. Existing framed message protocol and guarded receiver. Reviewed, not rerun here (no JDK). |
| Pixsel EverBoy A17 | 383e4e8506ee2e1aaade85dc3c6142e24a034653 | EB-A17.md blob 81b96e48c550c4a0eb6cbf50ab335a965ca624f5. Recover session-local mapped controls design and independent FPGA/host QA; not a qualified virtual link. No A17 physical acceptance inferred. |

Pocket Milo's existing historical evidence covers 56 remote waveforms, paired IR photo transfers, a synthetic wired Camera-style PRINT sender with a virtual printer receiver, preview/Save/Discard, 160x144 2bpp image storage (5760 bytes), non-destructive negative/mirror copies, and CRC/record commit semantics. Its documented all-final-ACK-loss asymmetry and physical testing gaps remain. These are *reported prior emulator tests*, not newly reproduced tests or proof of a Chromatic IR transceiver. Retain photo packet/lifecycle tests and explicit commit semantics; direct Camera SRAM extraction and outgoing printer are separate tasks. Do not import private saves or ROMs.

Lab18N's three distinct modes and 12-byte private nonce echo are useful before attempting HID. Its markers intentionally are not automatic BlueRetro connection candidates. The six recovered Python tests were executed without invoking the radio-facing entry point, confirming matching, mode distinction, and nonce validation. Lab23 message reports 0x70 / 0x71, 36 / 7 byte payloads, session lease, explicit local approval and encrypted+bonded policy are a different transport contract. Do not mix Lab18 markers with Lab23 payloads or claim the nonce echo is authentication. Reuse Lab23 only for its intended app protocol after actual secure transport observation, not as a replacement for standard BlueRetro gamepad input.

## Exact upstream bug reproduction
Run:
```sh
# Obtain or reuse the exact file, without editing it.
git clone https://github.com/untoxa/VGM_player.git vgm
git -C vgm checkout --detach d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff
python3 diagnostics/chr_r02_upstream_repro.py vgm/src/gb/everdrivex/diskio.c
```
The script verifies SHA-256 d13695ff34bd1a8d4055d6a071951137f55e22d71466bf972928ca2f7a854d0c, compiles the unmodified diskio.c in a temporary directory with a host C SPI stub and write configuration disabled. The stub provides a simulated accepted CMD17 and either 512 data bytes or a missing token. CardType is set directly for an isolated read path; initialization, GBDK, actual SPI peripheral, timing, cartridge register behavior, CRC production and physical recovery are not tested here.

- SDHC: LBA 7 succeeds; accepted CMD17 for LBA 8 returns no token. First read fails, but cache is incorrectly tagged as LBA 8. Next read of LBA 8 returns RES_OK and the stale LBA 7 byte without a new command.
- SDSC: LBA 2 converts to byte address 1024 and the function caches key 1024. Repeated LBA 2 unnecessarily rereads; LBA 1024 gets a false cache hit.
- Static issue not executed: unbounded bit-7 wait in spi.c, and unchecked memcpy offset/count in diskio.c. No unsafe host memory-overrun test was required.
- No upstream source copied to the research branch; only our harness is committed. Original source remains pinned and separately retrievable.

## Replacement safety contract — model only
```sh
python3 diagnostics/chr_r02_sector_model.py
```
20 tests passed: CMD17-only frame, CRC7 command reference, CRC16 data check, SDHC/SDSC addressing bounds, busy/R1/data timeouts, invalid token, truncated/extra data, corruption, cache validity/invalidation, strict slice bounds, and two independent scripted reads. Disagreement never emits a success digest. The model caches only fully validated 512-byte sectors under the *logical LBA*. It clears cached state on fault. Fresh reads cannot use cache.

The model takes in-memory fixtures and has no hardware transport. Busy/R1/token poll limits are fixture policies, not measured timeouts. It does not initialize a card; card identity/addressing/capacity metadata must be established and bounded first on actual hardware. It does not verify CS cleanup, lock restoration, per-byte BUSY deadlines, UART packet correlation, actual CRC responses, FAT32 layout or file transfers. A production adapter must fail closed on those before integration. No live code, flashing instructions or write paths are supplied.

## Build and Bluetooth qualification
- Chromatic MCU pin: 63ed3b62b16768ad2415c9e3b865b438ca40fcc6. Official README blob a785e58f710e48fa6153fbbea43695fc15d26bbf names IDF v5.3; tag resolved to e0991facf5ecb362af6aac1fae972139eb38d2e4. The project's dependency lock indicates 5.3.0. This is the candidate stock build environment; confirm installed tools and exact dependency versions before declaring reproducible. The FPGA pin remains a01aa375147943cbcd4a41f41585220d55e0c28a with Gowin 1.9.12.03.
- Espressif v5.3 `examples/bluetooth/esp_hid_device/README.md` blob 155d241ffe439073035387979c87e9d2fed512ec describes Classic/BLE/dual mode on ESP32; the demo is a mouse or consumer-control remote, *not* a neutral gamepad. `examples/bluetooth/esp_hid_host/README.md` blob 0e59e8a767ec0e28d0a415e433679fc0b23f791d describes dual-mode host and automatic connection; do not run its auto-connect operation on the user's hardware. Build-only review first.
- Reuse stock ESP-IDF HID device API in a separately gated build. Standard generic gamepad report and authentic identity, verify BlueRetro source for supported Classic class and BLE Appearance (generic gamepad 0x03C4). First test passive independent discovery; then owner-approved pairing (can persist bonds); then neutral reports; then a directional/button mapping and disconnect; no changed BlueRetro firmware or identity spoofing. ESP-IDF HID host for controller/keyboard is a subsequent *separate role*; test discovery, explicit peer selection, modifiers, key-up, repeat and release on disconnect. Do not auto-bind an unknown keyboard.
- Build-only next: stock MCU and stock FPGA in isolated checkouts; preserve exact version, assets, submodule and licenses; measure reproducible image and section sizes, keep all actual recovery artifacts owner-specific. For stock MCU, run only `idf.py set-target esp32` and `idf.py build` in an offline/disconnected development environment after provisioning dependencies. Separately build HID samples without flashing, then compare baseline vs isolated native test app. Later measure physical heap, max alloc block, stack margins, latency, radio/video coexistence and native controls before merging.
- This selected environment: Python 3.12.16, GCC 14.2.0 and Git 2.56.1 available. `idf.py`, `gw_sh`, `openFPGALoader`, `javac`, Docker not found on PATH. Attempted read-only GitHub ls-remote failed certificate verification; used the authorized GitHub connector for source. No disabling TLS or installing tools from unverified URLs. No firmware build or recovery execution. See receipt.

## Next physical diagnostic: gate A, observation only (not executed)
1. With stock configuration, owner supplies images of existing Chromatic firmware/version screen (if presented), X7 OS/version screen and BlueRetro adapter model/firmware if already known. Record model/revision without disassembly. Stock gameplay and X7 functionality are to remain unchanged; do not start a game if doing so changes RTC/save.
2. After explicit owner approval to enumerate USB only: use a known data-capable cable, observe OS device list before/after connecting the Chromatic in its normal operating state. On Windows use Device Manager, identify new devices by USB VID/PID/interface and COM number, if present. Record redacted IDs; do not open COM port, send commands, install drivers, enter update mode, mount or open any exposed storage, pair Bluetooth, or reset devices. OS may automatically enumerate; avoid exposed media/automount for this stage; stop if any unexpected storage or update prompt appears. If the unit's normal USB behavior or storage safety is uncertain, stop at step 1.
3. Acceptance: identify reproducible stock interface(s), no operation at any filesystem or cartridge interface, no unexpected device behavior. USB presence does not prove X7 microSD access or official restoration. Disconnect normally once done.
4. Separate future approval B: temporary FPGA SRAM Cart Clinic image and return-to-stock reset, only after matching official recovery assets plus model/revision and test cart are verified. Separate future approval C: explicit X7 control-register writes needed to clock read-only SPI on backed-up disposable media. No SD block writes and no live saves. Before read-only FAT32 traversal, require two physically separate CMD17 reads with CRC16, hash equality, cleanup verification, bounded wall-clock timeouts and confirmed known capacity. Do not enter B/C on this checkpoint. Physical testing of native Bluetooth also requires its own approvals.

## Scope retained
Wireless transfers, Google Drive via optional trusted companion, Camera extraction, IR, printer and photo management, EverBoy connectivity remain research requirements, not discarded. Review Shiny Relay for Wi-Fi link transport and ChroMagic for internal SD management separately; neither qualifies X7 direct storage or live firmware compatibility. Preserve official recovery, physical cartridge and EverDrive use, and native gameplay. No soldering, firmware flashing, filesystem writes or live save edits.

## Links
- [Pocket Milo recovery](https://github.com/chrismilne300/My-Little-Pocket-Milo/tree/7dfeb8534f0aa369d6c0624c08c81186c76889eb)
- [Lab18N](https://github.com/chrismilne300/Pixsel-Link/tree/160356304831a9fb02246b905ebb27b399f21332/lab18n)
- [Lab23 bridge](https://github.com/chrismilne300/Pixsel-Link/tree/c313b8f6292d1e4c66eb1b5669a1db74e14ef4f4/lab23bridge)
- [EverBoy A17](https://github.com/chrismilne300/Pixsel-EverBoy/blob/383e4e8506ee2e1aaade85dc3c6142e24a034653/EB-A17.md)
- [ESP-IDF HID device](https://github.com/espressif/esp-idf/tree/e0991facf5ecb362af6aac1fae972139eb38d2e4/examples/bluetooth/esp_hid_device)
- [ESP-IDF HID host](https://github.com/espressif/esp-idf/tree/e0991facf5ecb362af6aac1fae972139eb38d2e4/examples/bluetooth/esp_hid_host)
- [Existing driver](https://github.com/untoxa/VGM_player/tree/d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff)
