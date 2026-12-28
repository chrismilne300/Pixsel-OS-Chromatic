# CHR-R35 — exact-board recovery availability check

Scope: owner 2023 `GAME BOY PRO MAX` Kaico-labelled cart, CPLD1/BIOS1/OS1, GBC, software build 2016-12-16 02:14:28. Source and saved-file metadata investigation only; no firmware/device writes.

## Sources reviewed

- [Kaico firmware listing](https://www.kaicolabs.com/pages/downloads), GB/GBC Flash Cart Firmware & Software: one download, no revision chooser or model-specific recovery procedure. R32 already measured its archive (`c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455` ZIP, entry `a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae`) differing materially from the integrity-failed owner capture. Do not use as an interchangeable overlay or full recovery.
- [Kaico product information](https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart) describes ordinary plug-and-play ROM loading; does not document internal mapper, shadow SRAM, or firmware recovery.
- [Kaico official contact](https://www.kaicolabs.com/pages/contact): customerservice@kaico.co.uk, +44 (0) 115 871 2427, Mon–Fri 10am–5pm GMT.
- [Epilogue supported hardware](https://www.epilogue.co/support/hardware/flashcart-support) excludes SD game loaders and EverDrive from supported play/rewrite. The owner's GB Operator integrity check failed; only the previously verified prefix fingerprint is evidence. No full NOR-recovery path established.
- [2020 GAME Color EDGB review](https://blog.marg.host/2020/08/02/game-color-edgb-flash-cart/) describes original-series architecture, OS1 modified KY firmware from 2016, 8GB FAT32 SD. Community comparative evidence, not an exact board image.
- [2022 KY EDGBS PRO+ review](https://www.spaziotechitalia.it/2022/02/08/recensione-ky-edgbs-pro-clone-cinese-low-cost-everdrive-game-boy/) labels OS4 as likely modified OS1-era firmware, showing labels cannot qualify compatibility.
- [GBAtemp OS discussion](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/) reports sold-as-OS4 cart with OS1 and warns that merely cosmetic modifications can leave destructive clone checks; no exact board match. No community binaries downloaded or proposed.
- [ModRetro Cart Clinic documentation](https://support.modretro.com/en_us/chromatic-firmware-updater-ryhoYnzCx) restricts save support to ModRetro carts. [Third-party protocol description](https://github.com/kingbootoshi/chromatic-cli/blob/main/PROTOCOL.md) documents a temporary FPGA bitstream and direct bus reads; ordinary restore/verify/dump routines are not qualified for Kaico, and mapper/bank writes are possible. Already covered in R18 source audit; possible future separately approved raw-window capture only after auditing temporary bitstream and protocol, never a full recovery proof. No commands issued.

Saved-file metadata search by titles GBOS.GB, EDGB, Flashmaster returned only the already-known owner `Flashmaster Pro.gb` 32768 bytes and `Flashmaster pro.c` 995249 bytes. No independent exact original SD overlay was identified in saved files; owner's earlier local Windows backup folders can still contain files not uploaded.

## Decision / actionable gate

No exact factory OS1 image, official register map, supported independently verified restore path or exact open driver identified. As a bounded next action ask owner to search existing backed-up SD files for an original `GBOS.GB` without deploying anything. Vendor request should identify the 2023 PCB and exact firmware build plus EPM240T100C5N, M29W640FT, high-confidence W24L01Q-70LE. Request (1) original exact OS1 BIOS/GBOS image/checksum and documented recovery mechanism, (2) whether SD `EDGB/GBOS.GB` stages and executes from battery-backed SRAM without modifying NOR or save slots, (3) documented mapper entry/exit or approved read-only SD API. The mechanism must be proven before a live unverified command sequence; deleting a staged file alone is not a qualified recovery. This avoids replacing the known-working card or repeating generic firmware trials.
