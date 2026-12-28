# CHR-R30 — Kaico SD-entry qualification

Status: BLOCKED for a live SD-listing payload under the no-device-writes boundary. Offline source and documentation review; no hardware operated or firmware fetched. No ROM or firmware byte dumps included.

## Manufacturer sources

- [Kaico GB/GBC Flash Cart manual](https://cdn.shopify.com/s/files/1/1018/0254/1385/files/Kaico-GB-GBC-Flash-Cart.pdf?v=1781785408), four pages; available from [Kaico Product Manuals](https://www.kaicolabs.com/pages/product-manuals).
- [Kaico GB/GBC Flashmaster ED Pro](https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart), [Kaico firmware downloads](https://www.kaicolabs.com/pages/downloads), [Kaico contact](https://www.kaicolabs.com/pages/contact).

The manual documents normal ROM loading, replacement SD preparation with the official EDGB folder, home reset to the stock menu, and official OS compatibility. Its FAQ on p3 explicitly warns that OS downloads from elsewhere may brick the cartridge or fail to operate; only Kaico-published OS files are supported. Normal load/start stores game data in cartridge memory. It does not specify whether that storage is volatile, whether save synchronization occurs, any SD-access developer ABI, how to invoke it from a game, or whether recovery is guaranteed after an invalid replacement OS. Thus this is **not** documentation of a no-persistent-writes developer entry, nor permission to install an alternate GBOS.GB.

## Existing implementations reviewed

| Project / revision | Demonstrated scope | Kaico implication |
|---|---|---|
| [TXTReaderGB, README](https://github.com/RodrigoCard/TXTReaderGB/blob/b473b93aa8e83988a23dc35e83aa2093d51cf00b/README.md), commit b473b93aa8e83988a23dc35e83aa2093d51cf00b, blob 9012e5f7aed4a0e8fce6b40afbe803ca70cc94db, MIT | Modern EverDrive X3/X5/X7 and EZ Flash Junior, with one X7 verified by developer. Developer reports two older clones did not work. | Reuse UI/FAT reader and driver architecture after qualification, not modern X-series physical command sequences. No Kaico proof. |
| [VGM Player, README](https://github.com/untoxa/VGM_player/blob/d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff/README.md), commit d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff, blob 7f99ba6ff4986eb5e6679991b4dcf170ec71848f, MIT | Modern GB EverDrive X and EZ Flash Junior; separate Game Gear families. TXTReaderGB credits this foundation. | No claim that genuine first-generation GB or KY clone register entry is supported; do not confuse Game Gear classic support with GB classic. |
| [GBAtemp third-party clone discussion](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/page-2) | Reports an SD-based OS mechanism on certain unidentified/rebadged clones; also discusses incompatible OS risks. | Anecdotal, not owner PCB/firmware-specific, not a no-write guarantee. No binaries fetched or recommended. |

The open-source README revisions were independently obtained from the repository connector and checked against web-hosted documentation. Community reports concerning modern X-series revisions vary and are not evidence for the Kaico. The manufacturer-provided OS package was located via downloads page only, not fetched.

## Owner evidence and safety assessment

R29 verified that a 256-byte captured WRAM bootstrap block matches the owner's real R17P CRC32 597D9828 and prefix 3DE6E51B. This strengthens identification of that block, not of all capture bytes or a post-handoff MMIO interface. The owner GB Operator checksum warning still applies to the full capture. Offline analysis of the stock startup/overlay path leaves persistence and entry-mode uncertainty; a candidate erase-shaped routine remains present in the captured code. The owner archive mentions EDGB/GBOS.GB, while the owner's live SD inventory lacked it and their cartridge still started. Neither observation independently proves that overlay execution is volatile.

A homebrew program can implement FAT32 filename parsing using a host file-image/test backend without any hardware writes. That does **not** establish real on-card reads. The physical transport requires an access mode and command/control transactions that may use writes to memory-mapped registers, and we have not established what those addresses decode to in ordinary game mode. Moreover, normal cartridge ROM selection may itself program persistent memory or synchronize saves. No safe actual SD-entry procedure is documented by the reviewed sources. Avoid speculative executable probing, mode switching, loading an override GBOS.GB, flashing or save changes pending qualification.

## Precise evidence to request from Kaico

Contact: customerservice@kaico.co.uk (as documented by Kaico). No message sent.
- Identify PCB revision, CPLD/BIOS/OS compatibility from owner photos/system info, and whether the GB/GBC Flashmaster ED Pro uses the specific KY/EDGB architecture claimed by third parties.
- Whether loading a normal .gb game programs persistent NOR or backs up SRAM/saves and whether a write-free diagnostic can be started with stock firmware.
- Documentation or reference source for an SD-sector **read-only** interface and its required access mode, register map, command/response contract, timeouts, and documented safe return to ordinary gameplay.
- Whether SD-based GBOS.GB boot stages executable code only in volatile memory or changes nonvolatile storage; exact validated version/revision; documented recovery for an invalid image.
- Whether ROM enumeration is available from a game without entering a proprietary mode, or whether a supported, RAM-only development entry exists.

Until the exact access mode, register decode, and persistent side effects are independently established, live ROM listing remains unqualified. The safe engineering deliverable is a source/HW-independent host test of the parser and transport mock; it is not a successful live cartridge read.
