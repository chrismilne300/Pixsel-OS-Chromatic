# CHR-R02A — stock firmware inventory and Kaico alternative
Date: 2026-12-27. Owner-supplied photographs, reviewed visually. No physical command or device write performed by the research department.

## Observations (photograph evidence)
- Chromatic System / Firmware displays combined FW v4.6, MCU v0.13.8, FPGA v18.14.
- Kaico Flashmaster Pro (owner identification) displays its About menu on this Chromatic, crediting KY Technology and a 2014–2019 copyright range. This establishes observed menu display only, not SD transfer, all-game compatibility, internal hardware identity, or the exact Kaico OS version.
- Cart serial and photographs deliberately excluded from repository. Console hardware revision and backup/recovery image byte identity remain unverified.
- EverDrive GB X7 not presently available. Retain its separate target and CHR-R02 tests unchanged.

## Compatibility boundary
Kaico advertises the GB/GBC Flashmaster ED Pro as a microSD-based cart supporting GB/GBC files and cards up to 32 GB. A historical third-party report on another KY Technology-branded EDGB cartridge describes an older EverDrive-GB-derived OS; another report describes a KY EDGBS PRO+ variant. These are leads, not proof the owner's Kaico has identical silicon, mapper, register addresses, unlock semantics, SPI control, or recovery. Do not run the existing EverDrive X-series SD-access code or write to its control registers on this cart. No Krikzz or cross-model firmware updates. Vendor firmware page is a research reference only; no download/install requested.

## Updated target gates
1. Stock Chromatic USB interface inventory is cart-independent: observe normal USB enumeration on PC, preferably with cart removed only when powered off and no pending save; alternatively stop at the observed stock screen until safe. No COM open, driver installs, updater, storage mount or commands. Obtain explicit approval before connecting for diagnostics.
2. Independently identify Kaico exact product/OS via stock Device Info screen if available, without launching games or changing settings. Redact serial. Verify revision-specific documented mapper and SPI behavior offline; request vendor technical info if absent.
3. If qualified, design a Kaico-specific transport adapter with the existing host sector verification model, not an assumed EverDrive X7 register map. Require separate authorization for volatile FPGA load, cart bus control writes, and disposable-media read test, as already recorded in CHR-R01/R02. No device writes at this gate.
4. Native ESP32 Bluetooth research is independent of cartridge choice and can proceed offline. Actual physical pairing remains separate.

## Sources
- https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart
- https://www.kaicolabs.com/blogs/news/gb-gbc-flashmaster
- https://www.kaicolabs.com/pages/downloads
- https://blog.marg.host/2020/08/02/game-color-edgb-flash-cart/ (different cart, historical third-party account)
- https://www.spaziotechitalia.it/2022/02/08/recensione-ky-edgbs-pro-clone-cinese-low-cost-everdrive-game-boy/ (different variant, third-party account)

Status: inventory observed; USB enumeration not tested; Kaico register compatibility and microSD access NOT QUALIFIED. Firmware versions align with CHR-R01 source/release version labels, but build reproducibility and restoration not yet proven.

## CHR-R02B — Kaico System Information screen (owner photo)
Observed 27 December 2026:
- CPLD Version: 1
- BIOS Version: 1
- OS Version: 1
- System Type: GBC
- ASM Date: 16.12.2016; ASM Time: 2:14:28 (displayed metadata only; not independently verified manufacturing date).

The exact displayed software versions are now known. They are consistent with an earlier EDGB-style product rather than evidence of an official X-series X7. Stone Age Gamer lists X-series OS 1.00 as an August 2017 release and directs original EDGB users to separate legacy resources; historic reports of different KY-branded cards describe modified original EDGB OS 1. These facts do not prove identity of the cart logic or any register map. Searched for publicly documented original-EDGB SPI access and did not establish a verified Kaico-specific driver or safe register mapping. Do not load any original or X-series OS on the Kaico. Its exact PCB/CPLD implementation, physical SD access, and restore behavior remain unqualified.

Next gate A: stock Chromatic USB enumeration with the cartridge absent (remove only when powered off, no pending save), if owner agrees. Device Manager observation only; no update tool, port opening, mounted storage, or cartridge commands. Bluetooth offline work remains independent.

Additional reference: https://stoneagegamer.com/everdrive-gb-downloads.html (original vs X-series distinction and historical release chronology).
