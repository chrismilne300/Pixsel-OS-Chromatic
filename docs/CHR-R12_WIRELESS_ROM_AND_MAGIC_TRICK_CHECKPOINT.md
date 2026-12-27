# CHR-R12 — wireless ROM transfer and Magic Trick checkpoint

27 December 2026. No physical device action. Stock firmware and owner media untouched.

- [Shiny TLS host receipt](../evidence/CHR-R12_SHINYRELAY_TLS_HOST.txt), [hosted CI receipt](../evidence/CHR-R12_SHINYRELAY_TLS_CI.txt): exact sender from twodayslate/shinyrelay@f38b41dc689741e7a51eb4917077999e754c0600, blob 0fbd462ffd5b26cac2d6eb919fb8f95fee223e5a. Eight cases passed on original 32 KiB Pixsel A21 GB and synthetic bytes against loopback mock receiver. CI ran synthetic only. Certificate mismatch blocks upload; wrong returned digest fails, empty digest accepted upstream (future Pixsel must reject). Sender rejects NES/SMS extensions. No RF, real receiver, SD or hardware verification.
- [Magic Trick cores and cart detection](CHR-R12_MAGIC_TRICK_CORES_AND_CART_DETECTION.md): beta.17 1d687d20de6303ba2d55ad99300f57967600ab0d and beta.38 2935323deb5567f414a6008047a55f5802814423. NES parser, mock core handoff, 13 selected cartridge tests, 16 beta.38 boot fixture scenarios passed. Three asset tests excluded. No target build. SMS upstream license unresolved; source references only.
- [Wi-Fi and Kaico](CHR-R12_WIFI_KAICO_REUSE.md): six original Magic host test groups pass; 333 Shiny controller assertions pass in host test; warnings and limits in receipt. Magic internal SD and ModRetro-compatible NOR cart not Kaico microSD. Upstream X7 wireless installation simulated, prior X7 USB small write/readback upstream-reported only. Do not run write paths.
- [Original ROM and catalogue reuse](CHR-R12_ORIGINAL_ROM_AND_LIBRARY_REUSE.md): all four original ROMs emulated and byte-reproducible. Library test uses exact existing sector and FAT parser and Magic classifier. No physical boot or transfer.

ROM archive CHR-R12_Original_ROM_Transfer_Test_Pack.zip SHA256 7331fac6fffde3f79b7b2e275898b6871f72f22bf77ae025cd9dcb7b6de86430. Emulator atlas SHA256 610d5c20634c8c317094db277cd924180c60dd6db9637a244846efca82ece3d5. Both delivered privately via Library, no upstream code or binaries republished.

## Next gate
Separate stock recovery from Magic multiboot recovery; do not install any beta. Owner has Kaico KY CPLD/BIOS/OS 1, GBC, assembly 16.12.2016. Owner binary equivalence and mapped SD transport unqualified. Maintain read-only checks, no mapper commands, NVS, flash, SD or save writes; do not open COM port. R13 will model automatic library with unknown cartridge native fallback and distinct Kaico firmware research. Wireless target not yet available. Pixel 7 Bluetooth picture work R11 unchanged.
