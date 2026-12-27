# CHR-R11 — Pixel 7 → Chromatic picture transfer: reuse and source qualification

**Status (2026-12-27):** Existing Android sender source executed successfully on
a host, not the Pixel 7. A new bounded, RAM-only receiver for the **existing**
Adafruit Image Transfer wire format passed host tests. Firmware, BLE GATT,
physical RF, pairing, the installed phone APK, stock OSD on hardware, and
runtime memory are **not** qualified. No device connection, firmware flashing,
pairing, storage writes, save changes, driver installation, or radio activation
were performed. This is not a deployed feature.

## Reuse decision

Use the established **Adafruit Bluefruit Connect Image Transfer** function via
Nordic UART Service (NUS) rather than writing a phone app, inventing a photo
protocol or making an unmodified BlueRetro act as an unrelated file receiver.

- Source-qualified current repository:
  [Adafruit Bluefruit LE Connect Android V4](https://github.com/adafruit/Bluefruit_LE_Connect_Android_V4/tree/1ad31a97f90315da7403585d9ad64f6e9c1ca3fa),
  commit `1ad31a97f90315da7403585d9ad64f6e9c1ca3fa`, MIT license blob
  `13a521e0eb9f423a944e5f80aeb48484723f955b`.
  `app/build.gradle.kts` blob `c292048a39f8b1a74dced2ecef41356d865c347a`
  declares version 4.0.0 and package `com.adafruit.bluefruit.le.connect.v4`.
  [Official Google Play V4 listing](https://play.google.com/store/apps/details?id=com.adafruit.bluefruit.le.connect.v4)
  advertises image sending over UART. The listing reports initial V4 release on
  2026-02-20. Installed version/build and package binary equivalence with public
  source remain unverified. Do not install or sideload anything for R11.
- Previous [Android V2 repository, app version 3.5.0](https://github.com/adafruit/Bluefruit_LE_Connect_Android_V2/tree/f2fadabee9b05df1f62c9c97354813d1f8de943a),
  commit `f2fadabee9b05df1f62c9c97354813d1f8de943a`, same MIT license,
  archived 2026-02-16. Source-level tests run against both. V4 sendImage method,
  appendCrc, and standard resolution array are **byte-identical** to V3.5.0
  for the selected line ranges; no downgrade is needed based on this proof.
- [Official Image Transfer guide](https://learn.adafruit.com/bluefruit-le-connect/image-transfer)
  documents selecting a phone image, bit depth, preset size, and acknowledged
  versus faster unacknowledged transport.
- [Adafruit receiver precedent](https://github.com/adafruit/Adafruit_nRF52_Arduino/blob/a344abfec8b54e65f39882fc1ca3d50f7f0f056a/libraries/Bluefruit52Lib/examples/Peripheral/image_transfer/image_transfer.ino):
  pinned source `a344abfec8b54e65f39882fc1ca3d50f7f0f056a`, example blob
  `1a79bc8938076af7ebb4386f88c5007935bb5769`, example MIT notice and repository
  LGPL license blob `bcd96ec4141d8f18e0e5869b310c62dec66fd08b`. This existing
  phone-to-display example confirms the concept; do **not** transplant it:
  fragile incremental header handling, inadequate dimension validation,
  512-word row buffer, rendering before validity and checksum explicitly not
  checked. The CHR parser implements the same format, not a new transport.
  No upstream image, artwork, or application source copied into this repository.

## Exact source gates

Common files relative to app package root, V3
`app/src/main/java/com/adafruit/bluefruit/le/connect/`; V4 append `v4/`:

| Actual source | V3 blob / lines | V4 blob / lines |
|---|---|---|
| `app/imagetransfer/ImageTransferFragment.java` | `3debe152db2f5e62fe01b56f40c3e8f9e229ab96`, 777–859 | `e4cfccd1210db8a32f6d8d80d6999ac79a99a716`, 774–856 |
| `ble/central/BlePeripheralUart.java` | `c51a88916dc8b4eed40326173527a09812dbb859`, 308–322 | `eba5245377e446e1a3d930c3a2801b5cb06f9bcc`, 308–322 |
| `app/imagetransfer/ImageTransferFormatSelectorPageFragment.java` | `058c1ec86ea92341ce80d3973d59ac10d4d2b1f5`, 26–46 | `7c89d35af206afa07c09ca7056f17ee006feac60`, 26–46 |

The app sends `21 49 10` followed by 16-bit LE width and height,
row-major RGB565 pixels (low byte then high byte), and one's-complement byte
sum; the uint8 sum over the complete packet is 0xff. The guide calls the
trailer a CRC; it is specifically this simple checksum, **not a CRC polynomial
or authentication**. It does not detect all multiple compensating corruptions.
Actual Standard presets are 4×4, 8×8, 16×16, 32×32, 64×64, 128×128,
128×160, 160×80, 168×144, 212×104, 240×240, 250×122, 256×256, 296×128,
300×400, 320×240, 480×320, 512×512. First proof uses 4×4 RGB565 (40 bytes
total, 32 pixels bytes), not a useful full-size photo. Next candidate 32×32
(2056 bytes total, 2048 pixels bytes) requires a distinct capacity and memory
gate. Its sender fixture was generated but the R11 receiver **accepts 4×4 only**.
Stock OSD chroma-key magenta must be handled by display adapter.

## Genuine tests and reproducibility

`research/chr-r11/bluetooth/qualify_sender.py` obtains only the pinned
public source text and checks Git blob hashes before extracting the unchanged
two Java methods. Java source launcher executes the original RGB565 conversion,
header packing and checksum with a synthetic RGBA Bitmap/Canvas stand-in;
no Android graphics, crop, APK, Bluetooth stack or RF execution. An independent
mathematical byte oracle verifies all generated frames. Test colors are original
synthetic 4×4 cells with RGB888 row-major palette:
FF0000,00FF00,0000FF,FFFFFF; 000000,FFFF00,00FFFF,FF8000;
804000,808080,004080,80FF80; 202020,404040,8080FF,FFE0A0.
The magenta case changes only first cell to FF00FF.
32×32 is the same cells repeated 8×8 each.

| Fixture | Length | SHA256 (actual V3 and V4 identical) |
|---|---:|---|
| palette4 | 40 | `6539eb26e7d0e7bf19c4aece8faea7de04c79ee6ea6c9993a0c954121a49832e` |
| magenta4 | 40 | `1e4895dabde6d5b094e6c0d9dc52a4cfd393d5d55c5ea06a5d98aee77e9d613c` |
| palette32 | 2056 | `a404eef81e9387d3f1526642f8ed8fcd4ac230dc3b2827c93f070cb14a691323` |

`chr_r11_image_rx.{h,c}` uses no dynamic allocation, files, GATT, OSD or
firmware calls. Its 40-byte buffer is cleared on failure or abort and output
is copied only by a successful validated take, atomically clearing the authorised
session. The caller must serialize calls, allocate a unique nonzero owner
generation, cancel/reset on disconnected, timeout or user exit, and own output.
`test_image_rx.c` consumes the **actual Java-generated palette4 packet** and
checks 39 two-fragment boundaries, byte-by-byte, all 320 single-bit corruptions,
39 premature abort positions, owner mismatch, stale writes, no early output,
oversized/trailing/empty/null input, take and zeroing. These are host-simulated
calls, not BLE packet tests. **64-byte context is host ABI only**, not target
dynamic memory or timing qualification.

Local Java 21.0.13.1 + GCC 14.2.0 ASan/UBSan passed both versions and all three
fixtures compare binary-identical. Initial LeakSanitizer invocation failed due
to ptrace diagnostic restriction, so local run set `ASAN_OPTIONS=detect_leaks=0`;
no dynamic allocation in the C parser. Hosted V3 job used OpenJDK 17.0.21.1,
GCC 13.3.0 and normal ASan/UBSan settings; success
[run 52150880655/job 161261274617](https://github.com/chrismilne300/Pixsel-OS-Chromatic/actions/runs/52150880655/job/161261274617),
source commit `3ed8176a90d541cc5f97a8515355f82e3c38b16b`.
Local and initial hosted receipts:
`evidence/CHR-R11_BLE_PICTURE_LOCAL.txt`;
`evidence/CHR-R11_BLE_PICTURE_SENDER_INITIAL_CI.txt`.
V4 local test uses exact source; the initial hosted run covered only V3.5.
The updated workflow exercises both pins; record its actual run conclusion
separately.

Reproduce on a host (Java 17+ source launcher, Python3, C11 compiler; only
public source download and host temporary files):
```sh
d=research/chr-r11/bluetooth
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
python3 "$d/qualify_sender.py" --work-dir "$work/v3"
python3 "$d/qualify_sender.py" --app-version 4 --work-dir "$work/v4"
for n in palette4.bin magenta4.bin palette32.bin; do
    cmp "$work/v3/$n" "$work/v4/$n"
done
cc -std=c11 -Wall -Wextra -Werror -pedantic -g -fsanitize=address,undefined \
   "$d/chr_r11_image_rx.c" "$d/test_image_rx.c" -o "$work/test"
"$work/test" "$work/v3/palette4.bin"
"$work/test" "$work/v4/palette4.bin"
```
The script also accepts `--upstream-dir` containing the three source files
as an offline input and still validates exact Git blobs. No third-party Java
source is vendored. Source launcher temporary file contains extracted MIT
source; keep it local rather than committing it.

## Required R12 gate, no deployment

Phone is BLE central, Chromatic must be a GATT peripheral. V4's
`BlePeripheralUart.java` lines 34–36, 82–137 and 234–268 inspect:
- Nordic UART primary service `6e400001-b5a3-f393-e0a9-e50e24dcca9e`.
- Peripheral RX characteristic `6e400002-b5a3-f393-e0a9-e50e24dcca9e` is
  written by phone (with response for first diagnostic).
- Peripheral TX characteristic `6e400003-b5a3-f393-e0a9-e50e24dcca9e` must
  support notify and CCCD; app looks up both chars and reads CCCD then enables
  notifications even if only sending. Do not substitute unrelated serial,
  HID, BlueRetro config, or CircuitPython UUIDs.
- App option With Response is count=0 (V4 fragment line461, UART line238);
  ATT acknowledgements are not proof of full image integrity or display.
  App cancellation may leave an incomplete transfer; actual timeout/disconnect
  must cancel the parser.

Reuse existing Espressif ESP-IDF v5.3 components, exact
`e0991facf5ecb362af6aac1fae972139eb38d2e4`:
[`bleprph/main/gatt_svr.c`](https://github.com/espressif/esp-idf/blob/e0991facf5ecb362af6aac1fae972139eb38d2e4/examples/bluetooth/nimble/bleprph/main/gatt_svr.c)
blob `d48a35f0abf1069424ae00d9e5c9adc65f4f5b28`, demonstrates UUID128
registration, encrypted-access flags and bounded mbuf flattening (98–110);
`bleprph/main/main.c` blob `d86364c41ce06beac21899a6e191a165e9350fa7`
has GAP disconnect/ENC_CHANGE hooks. The files retain Apache Mynewt/Apache
license notices. [`ble_spp/spp_server/main/main.c`](https://github.com/espressif/esp-idf/blob/e0991facf5ecb362af6aac1fae972139eb38d2e4/examples/bluetooth/nimble/ble_spp/spp_server/main/main.c)
blob `0be28e157423b6173cd5a6867b7518e061bf5425`, Unlicense OR CC0-1.0,
uses virtual serial data but **a different vendor 16-bit UUID protocol**.
Do not use it as NUS without exact matching service definition; both samples
have automatic advertising / NVS erase on error, incompatible with project
preservation policy. Do not run wholesale.

1. Build an **isolated, never-called link-only** NUS service registration
   candidate with exactly these UUIDs, checked mbuf copy and bounded parser
   calls, no radio start, no automatic advertising, no bond/NVS erase or
   persistent storage. Match R08/R10 toolchain, partition/assets and record ELF
   symbols, static budgets and size. Integrate link-only with stock LVGL
   adapter (only after checksum, atomic take, ownership gate). No stock code
   activation by default.
2. Qualify host callbacks with synthetic mbuf fragmentation / out-of-bounds
   cases, explicit disconnect/abort/timeout and owner-generation policy.
   Demonstrate user-authorised single peer and transport phase controls.
   Define application handling for app retries, CCCD and stale sessions.
   Encryption/authentication/security policy and device-specific NVS/PHY
   behaviour require source/target validation; don't presume no physical writes
   merely by not calling files APIs. Persistent bonding prohibited for first
   read/RAM-only diagnostic.
3. Confirm original recovery, enough runtime heap, largest free block,
   allocation/stack high-water before/after NimBLE/service/display, cart/PPU
   stock timing and gameplay. Current R10 link-only static size/headroom
   measurements are not dynamic radio-memory proof. Stop if insufficient.
4. A separate explicitly authorized, reversible physical test would first
   need compatible and recoverable candidate firmware. The stock device's USB
   identification and existing ESP32 do not prove stock Bluetooth, NUS or OSD
   picture import. Do not ask user to pair or flash yet. Only at that gate use
   the official V4 app, 4×4 Standard, 16-bit and With Response; image transfer
   is a RAM-only diagnostic, not original save/cart/filesystem access.

## Deferred reuse findings (not blockers to first picture)

- Prior Pixsel Link BlueRetro Lab18 documented direct Android→unmodified
  BlueRetro data/photo route blocked; existing Elves/Nomad Lab17 retained.
  Repo `chrismilne300/Pixsel-Link@73f91865b0783a579db5fc1e65057dba90eb9624`,
  `docs/research/blueretro/README.md` blob
  `e67f941c0d4998f0575ed75a4a5664bfb430ec82`,
  Lab18 investigation blob `efba91a98c434725cb643ef3f9fae81edaa26efc`.
  BlueRetro configuration service is not qualified photo transport.
- Existing R09/R10 HID hat mapping remains separate. Official ESP-IDF v5.3 HID
  example `examples/bluetooth/esp_hid_device/main/esp_hid_device_main.c`
  blob `d3574bb5e591c7c47fb1da2434c6b20385810761`, GAP
  `68010a9e3ece71e52d954e37ac3c6230b391a983`, examples Unlicense OR CC0.
  NimBLE demo ignores appearance in GAP init, handles encryption events
  without gating status, automatically advertises, and includes bond/NVS
  erasure; don't copy lifecycle wholesale. Official host demo
  `examples/bluetooth/esp_hid_host/main/esp_hid_host_main.c`
  blob `420ff9d72bf166b50a4d73dead1650b3a6083169` (Unlicense OR CC0) scans
  and uses last discovered candidate; must enforce approved peer selection.
- `lemmingDev/ESP32-BLE-Gamepad@165dfb31208a9ea8848c719f68b85e3a3dcbea86`
  uses Arduino NimBLE library ≥2.6.0 (properties blob
  `0511fe4ccfcb142b0e807522dbb277dc30796dac`); license clearance not found,
  no import. `ricardoquesada/bluepad32@d49ff7afb30ea29317d913b1fdea4434515cfe6e`
  ESP32 docs blob `93b8b79606cda8191586dce3bcf20e1c82f57d1c` require IDF5.5+
  and BTstack patches; Apache 2 + separate BTstack terms. Not drop-in for 5.3.
- [Shiny Relay](https://shinyrelay.com/docs/) publicly describes wireless
  Chromatic link via ESP32/FPGA, not validated picture transfer or public
  reusable implementation/license. No service or firmware installer accessed.
  ChroMagic pinned `e611a1ef36eb9aa93f706d836f5b0e46129d7137`, notice blob
  `1ba6dcb1e338e12c937748ab6f231abc79371bd8` and GPLv3
  `f288702d2fa16d3cdf0035b15a9fcbc552cd88e7`; existing baseline uses its own
  storage, not X7 SD. No firmware imported or flashed.
- Existing Adafruit File Glider/ BLE File Transfer is a future arbitrary-file
  route, not needed for first picture and incompatible with stock firmware
  until receiver implemented. Public source pins
  `adafruit/Glider-for-Android@6aa112dae8e6efee9dd0247f3b55bba2aa83b305`,
  `adafruit/Adafruit_CircuitPython_BLE_File_Transfer@14c0870bc915aba90cf6e8a4002adeb563bc95fe`.
  Do not add files, Google Drive, Wi-Fi or persistence to R11's narrow test.
