# CHR-R13A — Kaico SD-loaded OS lead

27 December 2026. Addendum to [CHR-R13](CHR-R13_AUTOMATIC_FLASHCART_LIBRARY.md). User supplied Google AI Mode search excerpts; the claims have been checked against linked original pages, not treated as hardware evidence.

## Evidence and limitations

- [GBAtemp thread page 2](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/page-2), post by OmDRetro (9 Dec 2024), reports an OS 1 cartridge accepting an alternate v4 OS and describes a boot path using an EDGB-directory GBOS file loaded into RAM. Other commenters (11 Dec 2024, 30 Jan 2025, 29 Mar 2025) report working software on other EDGB-type hardware, including differently labelled revisions. The reports establish a credible community precedent, not an exact Kaico hardware match. No attached firmware fetched, executed or redistributed; no verification of claimed patched binary contents.
- [GBAtemp thread page 1](https://gbatemp.net/threads/firmware-for-gbc-flashcart.662203/) provides discussion of the same class of devices. No evidence retrieved establishes bootloader lock status, exact Kaico memory layout, arbitrary-code load acceptance, or permanent recovery on this owner's hardware.
- [Kaico product page](https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart) describes a plug-and-play GB/GBC flashcart; it does not document an SD-loaded OS extension API, firmware source or host-side access to the cartridge microSD.
- [ConsoleMods Wiki, revision 95520](https://consolemods.org/wiki/index.php?title=Game_Boy:Everdrive_GB&oldid=95520) documents reported clone-damaging behavior of official firmware and hardware-specific recovery constraints. This is risk context, not authorisation to use its suggested recovery methods. No hot-swapping, anti-clone bypass, unverified official/clone OS booting or flashing.
- Owner photograph: KY Technology, CPLD=1, BIOS=1, OS=1, GBC, assembly date 16.12.2016. Label and menu version similarity are NOT evidence of matched PCB, firmware or SD-register semantics.
- Prior vendor OS SHA256 in R13: a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae. Owner file matching unresolved.

## Revised development priority

Prefer a separately built, original SD-resident Kaico menu or diagnostic companion over internal firmware/CPLD replacement. This is a proposed approach, not a confirmed boot mechanism. Retain exact stock Kaico behavior, save handling, original boot path, and stock Chromatic MCU/FPGA recovery. The SD-resident code would still be able to issue dangerous commands if not audited; a spare SD alone is not protection for internal flash.

1. Independently read-only acquire only the owner's OS folder/filename inventory, sizes, and hashes; preserve original media. If EDGB/GBOS.GB exists, acquire that owner file privately for static identity comparison. If absent, do not infer that the RAM boot mechanism is unavailable; determine the stock boot path. No personal ROMs or saves requested.
2. Recover R06--R10 existing static OS findings before new analysis. Seek manufacturer boot contract, signed/verified original stock fallback and exact hardware access documentation. Keep X7, original EDGB and Kaico profiles separately qualified.
3. Design a minimal original diagnostic with no flash, save or SD write, only after load/entry contract established. Emulator/host CPU and filesystem fixtures first; source and disassembly audit for all I/O; no assumed MBC/SD-register compatibility, no attempt to bypass authentication or execute patched community files.
4. Later, with separately approved hardware diagnostic and demonstrated safe rollback, test a bounded identity/heartbeat, then one paired sector read, then enumerate read-only names and sizes. Feed qualified catalogue to existing R13 library policy and existing Magic Trick browser; retain a stock fallback. No target diagnostic built or run in this checkpoint.
5. Wireless picture and ROM transfer remain separate transport gates. SMS/NES need independently qualified FPGA cores; a Kaico software menu cannot add those cores to stock Chromatic.

## Result

Public community evidence supports prioritising the SD-loaded approach; exact owner compatibility remains unverified. No new code, binary, host tests, physical writes, media operations, flashing or installation performed in this addendum; previous R13 host-only tests remain the baseline. 

## Additional source correction

The [EverDrive GB Theme Editor](https://orangegb.com/everdrive-gb-editor/) explicitly offers both X-series and Original EverDrive GB model modes; the latter targets original OS v4 (7 June 2017) GBOS.GB. Thus the supplied search summary's X-only claim is contradicted by the tool's own documentation. The original v4 palette mode is a useful static-analysis reference, not evidence that any output is appropriate for Kaico OS v1 or a replacement menu. Do not apply its patches to owner media. No full alternative menu for the exact owner Kaico was found in the searches, which is not proof that none exists. No patched firmware downloads, tests or physical writes.

## Stock Chromatic firmware preferred (owner direction)

The owner prefers the SD-resident approach specifically to leave official Chromatic firmware untouched. Prioritise an independently proven stock-firmware communication path before custom Chromatic firmware. SD-loaded Kaico code does not itself prove access to the internal ESP32. If no stock-native route is exposed, a plug-in link-port bridge is a fallback (no soldering, no modification of Chromatic). [GB-Link](https://gblink.io/) upstream lists Chromatic compatibility for its link adapter and an in-development Wi-Fi Pro; [GB-Link firmware](https://github.com/GB-Link/GBLink-Firmware) includes GB/GBC and companion radio support; [GBPlay](https://github.com/mwpenny/gbplay) contains exploratory ESP32 GB/GBC link code. These are source leads, not proven Kaico ROM transfer support. Reuse existing Pixsel Link work first and establish read-only payload integrity over the stock link before any media write. Native ESP32, external bridge and file storage each require independent hardware qualification. No purchase, hardware use, firmware change or new test in this checkpoint.
