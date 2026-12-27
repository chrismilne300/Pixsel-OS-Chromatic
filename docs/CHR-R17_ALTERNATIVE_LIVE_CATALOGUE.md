# CHR-R17 — alternative live catalogue and passive bus research

Date: 2026-12-27. Scope: Kaico GB/GBC Flashmaster ED Pro on stock ModRetro Chromatic; no firmware/card writes, no probing undocumented registers. Desk research only; no physical test performed.

## Findings and go/no-go

- **Owner-reported**: R15A launched on the Kaico/Chromatic, FAT32 volume at D: with size 8,037,314,560 bytes. Photos identify KY Technology OS/BIOS/CPLD 1, assembly date 16.12.2016. No PXR15A.gb hash output was supplied. No ordinary-ROM microSD read was demonstrated.
- **Vendor-described**: the stock Kaico menu lists folders and loads GB/GBC ROMs from microSD; stock menu access is not evidence that a launched ordinary ROM can access SD directly.
- **Not qualified**: a compatible ordinary-ROM SD interface, stable post-launch SD mapping, safe access/return sequence or a third-party Kaico native reader. Existing X7 reader software cannot establish Classic/Kaico compatibility; a user even reports failure with TXTReaderGB and VGM_player on a genuine X7 model 17 Rev.C OS 1.06. This anecdote is neither a hardware qualification nor evidence of Kaico failure.
- **No live Pixsel catalogue release** absent a qualified low-level transport. PC-generated filename snapshots are not live and must not be substituted for the requested feature. Do not generate one without owner agreement.
- Stock menu operation is the only presently evidenced local catalogue path on the cartridge. Normal game launching can entail save housekeeping and internal programming on flashcarts, so no additional launch is approved by this research.

## No-solder passive mapping observation — possible external research fixture, not qualified

Existing open hardware **GB Interceptor** is an adapter between an unmodified Game Boy and normal cartridge. Its RP2040 observes the cartridge bus and the stock firmware exposes an emulated video stream (not a raw trace). The source/design can be studied without modifying the Chromatic or Kaico.

- Canonical repo https://github.com/Staacks/gbinterceptor ; connector-observed commit https://github.com/Staacks/gbinterceptor/commit/b66b57397b0b00c770bc61cea302a83238a674af (message "Push version to 1.2.3", recorded 2026-11-21; not asserting web's main branch HEAD matches). Repo states GPL-3 code, CC-BY 4.0 design; no code reused yet.
- https://github.com/gusmanb/logicanalyzer/discussions/204 (2025-03-06): a community contributor reported sensible acquisition with analyzer firmware on the Interceptor. Capturing all data lines presented 24/28 channel problems; complex triggers needed hardware modification in that experiment. It is a candidate research fixture, not a ready no-solder complete-address/data capture solution. Do not copy that modification or flash any hardware.
- https://github.com/Staacks/gbinterceptor/blob/b66b57397b0b00c770bc61cea302a83238a674af/firmware/memory-bus.pio — source candidate for a later offline capture audit; not executed here.
- An already assembled passive passthrough fixture with breakout and voltage-compatible high-impedance logic analyzer input could in principle observe address[15:0], data[7:0], read/write strobes, chip-select and optionally clock/reset. It must be separately checked for correct pinout, mechanical fit, voltage levels, isolated power design, lack of bus drive/backfeed, channel count, adequate sampling and trigger capability, and signal integrity before use. No verified exact Chromatic+Kaico fixture or trace was found. Do not connect anything tonight solely on this report.
- One commercial passthrough breakout listing explicitly warns that its fixture can cause game and save problems (https://www.etsy.com/uk/listing/1413849592/gameboy-breakout-passthrough-cartridge). This is not a recommendation or a qualified passive design.
- ModRetro **Cart Clinic** is explicitly a cartridge update workflow for ModRetro game cartridges; it is neither passive tracing nor supported Kaico access. Do not use it. https://support.modretro.com/en_us/chromatic-firmware-updater-ryhoYnzCx ; https://modretro.com/blogs/blog/cart-clinic-update-modretro-games .
- A passive trace that only observes existing stock-menu directory traversal could establish observed bus cycles during that mode, and observing the handoff to a game could characterize the state transition. Neither by itself proves the required post-game re-entry sequence or its safety. Validation of any candidate sequence would still need vendor documentation or independently corroborated electrical/logic evidence and explicit authorization. Normal menu activity may itself include cartridge/SD housekeeping; passive observer means no added drive or commands, not a guarantee the stock cartridge never writes. Avoid even stock-game launching for new trace collection until save/card risks are separately approved and controlled.

## Narrow read-only reference test available now

No need to repeat the already evidenced menu launch or modify the card. If the owner still has the SD connected to a PC, a read-only filename count of one known game directory can be a later ground truth for the actual live reader, without copying contents or transmitting a private library listing. E.g. run only if D: is the correct drive and this directory exists:

```powershell
@(Get-ChildItem -LiteralPath 'D:\GB' -File -ErrorAction Stop |
  Where-Object { $_.Extension -in '.gb', '.gbc' }).Count
```

This is a single-folder host count; not a recursive scan, not hardware proof, not a ROM build. Windows itself may have independently modified a normally mounted card. No commands to device interfaces.

## Vendor question (draft, not sent)

To: customerservice@kaico.co.uk
Subject: Developer documentation request — Flashmaster ED Pro GB/GBC read-only microSD interface

We are developing an original Game Boy homebrew ROM, loaded normally from the stock menu of a Kaico GB/GBC Flashmaster ED Pro. The unit reports KY Technology, CPLD 1, BIOS 1, OS 1, assembly date 16 December 2016. It boots on an unmodified ModRetro Chromatic. We want the homebrew to list GB/GBC filenames on the cartridge's FAT32 microSD without modifying the console, cartridge firmware or existing saves.

After loading an ordinary .gb ROM, is read-only sector access to the microSD supported in the game mapping? If so, could you supply or identify the exact-revision developer API, register/command documentation or source example, including any safe non-persistent transition to and from SD access, prerequisites, timing, mapper and save side effects, guaranteed read-only operations, and a documented reset/recovery procedure? Is the boot ROM or CPLD intentionally designed to prevent such access after the stock menu hands off to a game? We do not need firmware images or any firmware update; we intend to keep the existing installation unchanged.

## Public-source search trail

- Official Kaico product page: https://www.kaicolabs.com/products/kaico-gb-gbc-flash-cart — ordinary card file setup and stock menu support only, no documented homebrew SD hook found.
- Official Kaico blog: https://www.kaicolabs.com/blogs/news/gb-gbc-flashmaster — advertises microSD up to 32GB and stock menu folders/saves. No post-game API shown.
- Official contact: https://www.kaicolabs.com/pages/contact — support email above.
- https://itch.io/t/5428194/how-do-you-add-your-txt-files-exactly — third-party X7 reader discussion; failure anecdote only. Search result canonical slug may differ; recovered link in source is https://itch.io/t/5428194/how-to-you-add-your-txt-files-exactly .
- https://videogameperfection.com/2015/10/02/everdrive-gb-review/ — original EverDrive GB operates a stock menu and describes launch flash/save handling; independent historical review, not evidence of exact Kaico implementation.
- Search queries included original EverDrive GB/Classic and Kaico microSD homebrew reader, EDGB specific source/register search, developer SDK, pass-through logic analyzer, GB Interceptor raw capture, and Cart Clinic. Absence of a found solution is not proof that none exists.

## Gate for tonight

Do not publish an unverified .gb as a working live reader. R15A boot and host FAT parser remain separate verified milestones. A developer API or independently corroborated safe transport is the missing prerequisite; then prove a single read-only sector access on an explicitly approved spare setup before a live catalogue.
