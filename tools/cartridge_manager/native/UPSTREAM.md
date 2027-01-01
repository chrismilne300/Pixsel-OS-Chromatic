# Pixsel X7 native verification

These tests run on a Linux PC with disposable FAT32 images and synthetic data. The compiler links the real Shiny Relay controller, filesystem planner, SHA-256 implementation and firmware FatFs including the Unicode table. The upstream host harness simulates PSRAM, flash, the cartridge, SD I/O and operating system services. It cannot establish electrical compatibility, power-loss safety on physical media, or successful game launches.

## Reproduce

Use a [Shiny Relay source checkout](https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600) at revision `f38b41dc689741e7a51eb4917077999e754c0600`. The [source archive](https://github.com/twodayslate/shinyrelay/archive/f38b41dc689741e7a51eb4917077999e754c0600.zip) can also be extracted locally. From the Pixsel directory containing `test_core.py`, run the command below with the extracted source root as its argument.

```sh
python3 -B native/verify_upstream.py /path/to/shinyrelay
```

The tested environment used Python 3.12, GCC 14 and OpenSSL 3.5 with development headers. The script needs a GNU C11 compiler named `cc` or selected via `CC`, and libcrypto. There is no Python package dependency. The script verifies SHA-256 for 33 upstream source inputs after LF normalization and copies only those files into temporary storage. No upstream checkout files change. Use `--stock-only` for the eight upstream cases alone.

## Interpreting the run

| Group | Cases | Coverage |
| --- | ---: | --- |
| Original host driver | 7 | ROM-only success and six injected faults |
| Direct upstream pair | 1 | The test driver passes a 32 KiB ROM and 32 KiB save to `X7_Save` |
| Pixsel adapter | 12 | Two successful pairs, six injected faults and four refusals before any bridge activity |

The first successful Pixsel call stores a synthetic 32 KiB ROM and 32 KiB save. A 2 MiB ROM with a different 32 KiB save then requests the same name. The independent Python FAT reader checks both pairs, including the matching numbered names, and the original fixture files byte for byte.

Expected faults include a torn write, a changed SRAM capture, a mismatched payload CRC, failed readback, missing exit confirmation and a corrupt recovery record. The four invalid-input cases cover the cartridge header checksum, unsupported mapper, wrong save capacity and wrong extension. A final `PASS` means the expected failures were handled as asserted in the model.

Only the temporary host driver changes to invoke a pair or the Pixsel adapter and check early refusals. The implementation still requires an integrated receiver to stage the ROM followed by the raw save in PSRAM. This test does not install firmware, transfer RTC state, or exercise a physical cartridge.

[Upstream physical test limits](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-usb-validation.md#L185-L192) and [on-device transfer design](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/docs/everdrive-destinations.md) explain the remaining hardware checks.

## Integrating the handheld download worker

The [pinned Shiny Relay fork](https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600) already has a SYSTEM > DOWNLOAD destination for the X7. This adapter reuses that existing menu and the worker after PSRAM staging. It makes no change to upstream standalone ROM, standalone save, AirDrop or other destination handling. Only paired transfers enter the Pixsel validator. It does not add a server, upload files or install firmware.

Run these from the Cartridge Manager directory using a local pinned checkout. The first command tests the generated code. The second writes four files under a fresh overlay folder, leaving the checkout untouched.

```sh
python3 -B native/test_worker.py /path/to/shinyrelay
python3 -B native/integrate.py /path/to/shinyrelay /path/to/new-overlay
```

The overlay includes the component CMake source list, wireless dispatch change and two Pixsel C files. It is for merging into a disposable development checkout of the pinned revision only. No ESP-IDF image, network service test or physical qualification is implied. Existing manufacturer firmware and the isolated FPGA diagnostic remain unchanged.

The generated worker test compiles the exact task body from the overlay. It substitutes a completed transfer in PSRAM and a task cleanup stub. It exercises the real controller, journal and filesystem against a simulated card for a 1 MiB ROM and 32 KiB save plus six fault conditions. It does not exercise the network, receiver, scheduler or power circuitry.

The pair needs a matching lowercase .gb or .gbc suffix derived from the colour flag, a 12–40 character simple ASCII stem and a standard mapper save size. Total staged size cannot exceed 4 MiB. Use an unused stem. The upstream planner versions collisions in its target paths. Its namespace checks are narrower than the desktop card scan. A pending save in SRAM can be newer than the microSD copy. Preserve both. Do not send any personal data to a public relay for testing.

The native integration is dated 1 January 2027. Retain the upstream Shiny Relay licence and notices, including [NOTICE.md](https://github.com/twodayslate/shinyrelay/blob/f38b41dc689741e7a51eb4917077999e754c0600/NOTICE.md). The Pixsel C adapter in this directory uses GPL-3.0-only. No compiled upstream firmware is distributed.
