# CHR-R41 — Magic Trick beta 40 SD and cartridge boundary

Examined 29 December 2026; host-only. Sources from [Magic Trick v1.0.0-beta.40](https://github.com/agentichunter-blip/magic-trick/tree/9dc18ecb9a589351354b14075f31cc36bcf046de), tag resolved to commit `9dc18ecb9a589351354b14075f31cc36bcf046de`. SOURCE_SNAPSHOT.json records original upstream MCU `776920033b8d455aff20af94b2aaefa174d4bab3`, FPGA `de55c977666f16ba2f894ac09cc27c6e29420105`, MiSTer Game Boy `e2711f74ffcd4815fb077747e999764cfbd4ec41`. This is not a recovery image or a hardware-qualified build.

## Proven code paths; no cartridge microSD path

- [mcu/main/sd_card.c#L188-L265](https://github.com/agentichunter-blip/magic-trick/blob/9dc18ecb9a589351354b14075f31cc36bcf046de/mcu/main/sd_card.c#L188-L265): ESP-IDF SDMMC host, 1-bit physical Chromatic socket, FatFs VFS mount. `SDCard_MountPhysical` opts out of virtual store.
- [sd_card.c#L30-L38](https://github.com/agentichunter-blip/magic-trick/blob/9dc18ecb9a589351354b14075f31cc36bcf046de/mcu/main/sd_card.c#L30-L38) and lines 82–177: virtual /sdcard is a region of MCU SPI flash, not Kaico microSD, and normal mounting may format that internal store if required. No physical media writes allowed in current gate; never run the write probe.
- [cart_store.h#L3-L34](https://github.com/agentichunter-blip/magic-trick/blob/9dc18ecb9a589351354b14075f31cc36bcf046de/mcu/main/cart_store.h#L3-L34): /cart is a read-only VFS representing proprietary MAGICTRICKCART01/02 directory in cartridge NOR, not FAT32 media. MBC5 linear NOR offsets. cart_store.c lines 375–407 scans this proprietary directory only.
- [pc_sd.c#L398-L495](https://github.com/agentichunter-blip/magic-trick/blob/9dc18ecb9a589351354b14075f31cc36bcf046de/mcu/main/pc_sd.c#L398-L495): raw cartridge protocol dispatch separate from the physical SD ops. Commands include NOR erase/program and save write. PC SD lines 545–595 mounts internal physical SD and runs USB CF01 protocol; no Kaico SD access.
- [cart_store.c#L1909-L1940](https://github.com/agentichunter-blip/magic-trick/blob/9dc18ecb9a589351354b14075f31cc36bcf046de/mcu/main/cart_store.c#L1909-L1940): CartStore_FlashBegin calls IdentifyChip, which performs AMD command writes in lines 1333–1426 even before an external client requests a read.
- [cart_bulk.c#L993-L1047](https://github.com/agentichunter-blip/magic-trick/blob/9dc18ecb9a589351354b14075f31cc36bcf046de/mcu/main/cart_bulk.c#L993-L1047): ROM ReadCart changes mapper banks; exit also restores mapper by writes. A read at application level is not necessarily read-only cartridge bus behavior. Do not use generic NOR detection or unknown mapper writes on Kaico.
- `cart_link.h/c`, `cart_bulk.h/c`, and [cart_maintenance_engine.sv](https://github.com/agentichunter-blip/magic-trick/blob/9dc18ecb9a589351354b14075f31cc36bcf046de/fpga/esp32t/src/rtl/BSP/cart_maintenance_engine.sv) expose an FPGA maintenance bus with 16-bit address read/write commands. This is a candidate future transport for a qualified Kaico-specific backend, but no Kaico controller protocol or safe OS-mode entry was located. Raw contiguous 1 KiB reads must not be aimed blindly at peripheral registers.
- `sd_list.c` lines 15–47 enumerates a real FAT mount via f_opendir/f_readdir; `sd_publish.c` lines 7–32 implements staging/rename recovery. Reuse concepts or license-compatible upstream components after backend qualification, not as direct cartridge SD access.
- Release notes mention EverDrive boot-once compatibility (double startup could hang X7); this is not SD access. Installer supported target is appropriate MBC5/AMD-style Flash NOR (32 MiB cap), not the Kaico controller.

## Executed host tests

Source files and stubs fetched from GitHub at exact tag commit, checked byte-for-byte against the API's Git blob SHA-1, and SHA-256 recorded in source-manifest.tsv. GCC Debian 14.2.0-19. Tests recompiled/rerun successfully in /tmp only. See host-results.txt.

- cart_banks_test: OK — synthetic mapper banking, mirrored banks, blank-memory ambiguity, 2/4/8/32 MiB capacities.
- cart_mapper_test: PASS — mapper parsing.
- sd_mount_test: exit 0 — stubbed physical SDMMC mount, response detection, mutual exclusion, physical-only versus virtual store behavior, formatting policy. Logs mentioning formatting are mocked, NOT actual flash or card writes.

None prove Kaico operation, physical Chromatic I/O, wireless transfer to cartridge, or successful firmware recovery. Upstream GPL-3.0 applies; no upstream binary or driver files transferred into Pixsel's repository in this research.

## Integration and next diagnostic

Retain the existing CHR-R40 LR35902/FAT32 stack and its offline geometry tests as the candidate Kaico backend. Do not replace it with Magic Trick's internal SDMMC or NOR cartridge implementation. Stock Kaico menu browsing, standard .gb boot and prior R36C cached names are distinct evidence; R36C says NO LIVE SD ACCESS. Recover exact original Kaico GBOS.GB / stock OS artifact, or independently establish the boot/OS-mode transition using reviewed revision-matched controller evidence. Capture hash, provenance, exact identity, and recovery requirements. Do not run official EverDrive or generic NOR probes on the clone.

Before any hardware probe: (1) maintain a read-only host-derived reference for the known-good development card, including sector 0, FAT32 BPB and root names; (2) qualify a diagnostic that explicitly excludes NOR commands, flash erase/program, SRAM/save writes, SD CMD24/CMD25 and uncontrolled mapper access; (3) demonstrate identical offline expected and actual parsed names on a synthetic sector fixture; (4) once a compatible mode entry is verified and approved on real hardware, perform a bounded sector-read-only test and compare bytes and real directory names against host-derived evidence. Only operational register control required for a known SD read may be considered after reviewing side effects. Stop before physical writes. No wireless delivery claim until fresh, previously uncached filenames appear through the actual Kaico backend.

A firmware-free Chromatic path cannot reuse ESP32/FPGA Magic Trick code simply by copying a .gb file. A distinct future MCU/FPGA branch is required for native Wi-Fi integration, unless an existing qualified stock communication link can be demonstrated.
