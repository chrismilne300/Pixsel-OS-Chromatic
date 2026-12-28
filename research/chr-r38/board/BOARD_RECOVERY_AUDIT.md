# CHR-R38 — Kaico 2023 PCB identification and recovery qualification

2026-12-28; desk research only. No cartridge opened, powered, queried or programmed in this task. No new firmware downloaded, no SD images or vendor saves distributed, no vendor contacted. Scope: establish whether hardware family resemblance or chip capabilities amount to documented safe live SD entry/exit or recoverability. **They do not.**

## Exact owner identification vs comparative board

Owner identification is based on the earlier user-supplied photos and version screens, not a new bench inspection: GAME BOY PRO MAX ©2023 low-power PCB, Kaico Flashmaster Pro GB/GBC; KY Technology CPLD1 BIOS1 OS1 build 16.12.2016 02:14:28. Reported components: EPM240T100C5N CPLD, ST M29W640FT 64-Mbit NOR, probable Winbond W24L01Q-70LE (marking read as 24L010-70LF; exact package suffix remains unconfirmed), two LVCH162245A transceivers, CR1220, microSD socket, menu/reset button K1. Do not infer wiring from the component list.

A separate photographed board on ConsoleArtisan, *Flash Carts, Clones and Bootlegs: What Is Actually Inside Them* ([article](https://consoleartisan.com/reference/cartridge-level-shifting/), GB Pro+ section, retrieved 2026-12-28; lines 240–264 in web rendering), provides a useful positive and negative comparison:

| Observable | Owner 2023 Kaico | Photographer's 2024 GB Pro+ REV.H |
|---|---|---|
| CPLD | EPM240T100C5N | EPM240T100C5N |
| NOR | M29W640FT | M29W640FT |
| SRAM | probable W24L01Q-70LE | M68AW127 |
| Power retention | CR1220 | CR1220 |
| External bus buffers | Two LVCH162245A | Seven 100-ohm resistor networks; no transceivers |
| PCB marking | GAME BOY PRO MAX 2023 | GB Pro+ REV.H 2024 |

Both share the CPLD/NOR pair and broadly similar architecture, but the second board's SRAM, silkscreen and bus interfacing differ. It is not the owner's revision. Its author's hypotheses about save RAM, connections and circuit performance cannot be inherited as proofs. The photographs do not disclose a particular CPLD bitstream, reset pin mapping, safe software access mode, exact NOR boot address, chip protection state or recovery recipe.

## Component manufacturer documentation

* Altera MAX II Device Handbook, UFM storage table, [manufacturer handbook mirrored here](https://device.report/m/a477e475bfe088c393fda527b502e73c2497f2884017ea8bc5a17d2b45c344d2) and [AN631 mirrored here](https://manuals.plus/m/8ecaf99cfaeffbe96968b065b092d04bcdc08ab8e76515bce89639cd29b01da6): EPM240 user flash capacity 8,192 bits (1,024 bytes); this is distinct from the configuration flash. This UFM alone is too small to contain the 32,768-byte ROM dump/menu. It does not establish where that code is physically located or how power-on bank selection works.
* ST M29W640FT/FB manufacturer datasheet, December 2006-era 71-page revision, [Farnell mirror](https://www.farnell.com/datasheets/82274.pdf), section 3.6.2 and Appendix A: 64-Mbit boot-block NOR; support for block protection; the VPP/WP input can protect the two outer boot blocks. The actual protection state, physical wire level/address range and whether the Kaico stores its immutable loader in those blocks are unknown. A block-protection capability is **not** proof that an SD overlay is volatile or recoverable. No attempt to read an ID or protection state via command sequences is proposed.
* Winbond W24L01 manufacturer datasheet, [mirror](https://datasheet4u.com/pdf-down/W/2/4/W24L01_Winbond.pdf), ordering information p.8: W24L01Q-70LE is a listed 70 ns small TSOP part, with supply between 2.7 V and 3.6 V; family is 128K x 8 (131,072 bytes). The owner's ambiguous visual marking is consistent, not conclusive.
* Nexperia 74LVC162245A/74LVCH162245A [PDF rev. 10, 22 Apr 2024](https://assets.nexperia.com/documents/data-sheet/74LVC_LVCH162245A.pdf): 16-bit direction-controlled transceiver, output enable and 30-ohm termination, withstands 5 V input. This corroborates the component class only. No actual manufacturer or signal routing is assigned to the owner's parts from this generic reference.

Arithmetic only: if the two stock logical bank ranges (08..0F and 18..1F) were disjoint 4 KiB blocks in 128 KiB SRAM, each spans 32 KiB; the two would fit in 64 KiB out of 128 KiB. The owner capture's R37 startup and overlay traces are consistent with such a hypothetical organization. Capacity cannot show these bank numbers decode to that SRAM, that saves lie elsewhere, or that the bank exit resets correctly. A physical register decode table is still required.

## Vendor support and supplied archive

The official [Kaico product page](https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart) and [December 12, 2026 product guide](https://www.kaicolabs.com/blogs/news/gb-gbc-flashmaster) describe normal user loading from microSD and a stock menu; they do not document an SD register interface, an overlay API, or a board-specific immutable recovery mode. The [official downloads index](https://www.kaicolabs.com/pages/downloads) lists a GB/GBC cartridge firmware/software package and support contact, but not applicability to exact 2023/KY build. No separate archive fetched.

The prior owner-supplied archive, SHA-256 c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455, contained 32,768-byte EDGB/GBOS.GB (hash a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae), a short text instruction describing copying the EDGB folder onto the card and twelve 32,768-byte save files. It does not include authoritative CPLD mapping, original factory boot image, immutable-region map or recovery guide. It also is not a blank save tree. The R36 audit corroborated owner WRAM allocation pointers against physical photos, whereas archive code allocates different addresses. Existing owner dump SHA-256 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd carried the GB Operator integrity warning, so no factory authenticity assigned. These observations do not qualify the archive as safe for installation.

## Exact information to request from Kaico (draft only)

Public support address: customerservice@kaico.co.uk, from the official [contact page](https://www.kaicolabs.com/pages/contact) / downloads index. Do not send without user's request.

Subject: Technical documentation / safe recovery for GB/GBC Flashmaster Pro 2023

Hello Kaico team,

I own a GB/GBC Flashmaster Pro cartridge whose PCB is marked GAME BOY PRO MAX ©2023. The menu reports KY Technology CPLD1, BIOS1, OS1, build 16.12.2016 02:14:28. The goal is to make a read-only homebrew catalogue of the microSD filesystem without changing the cartridge firmware, saves, or handheld firmware.

Can you confirm the exact board revision, the applicable official GBOS.GB revision and preferably its SHA-256? Does this PCB have a documented way to run a homebrew application with access to its SD controller from normal game mode, or an official SDK/read-only register description? If the stock SD menu accepts a temporary overlay, is it confined to volatile or battery-backed SRAM, and can it ever program NOR or CPLD configuration? Is returning to stock after removing the SD card guaranteed, or is an independently verified factory recovery procedure required? In particular, is the write-protection of the NOR boot region documented for this revision, and can Kaico supply a recovery package and service route specific to it?

I do not intend to flash or modify the cartridge and would appreciate clarification or an appropriate technical contact. Thank you.

## Gate

Live operation remains BLOCKED pending an authoritative board-specific mode/exit and recovery specification, or a separately reviewed passive observation that can unambiguously resolve decoding without driving the cartridge. The next research task should continue the safe read-only software adaptation offline. No generic lookalike driver, third-party clone updater, vendor SD package, unknown flag or JTAG programming action is authorized. Physical restore claims must be independently demonstrated before any deployment. A 2024 comparison and manufacturer capabilities are useful prior evidence, not access permissions.
