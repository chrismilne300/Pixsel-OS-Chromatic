# CHR-R34 U3 identification (2026-12-28)

Owner photographs of the 2023 GAME BOY PRO MAX board show a globe/grid logo and marking consistent with **Winbond W24L01Q-70LE**, not the earlier literal reading 24L010. The Q character has a small tail and can look like zero in the photo. This is a high-confidence photographic identification, not electrical authentication.

## Corroboration

- Winbond W24L01 datasheet, revision A6 (2002-01-02), p1: 131072 x 8 static RAM (128 KiB); 2.7–3.6 V operation; 1.5 V minimum data retention; battery backup capable. Standard and small 32-pin TSOP packages. https://datasheet4u.com/pdf-down/W/2/4/W24L01_Winbond.pdf#page=1
- Same datasheet, p8 ordering information: exact listed part W24L01Q-70LE is small type-one TSOP, 70 ns, 2.7–3.6 V, −20 to +85 °C. https://datasheet4u.com/pdf-down/W/2/4/W24L01_Winbond.pdf#page=8
- Historical Winbond chip logo documented as globe/grid with stylized bars in Winbond W83628AG/W83629AG datasheet revision 1.2 (January 2008), top marking section p58 (PDF page63). This matches visible U3 logo. https://static6.arrow.com/aropdfconversion/a3af23e130489ef10c2daeb9d62dfc7f03de21be/w83628ag_w83629g.pdf#page=63
- Package proportions also agree with 8 x 13.4 mm SRAM versus the 12 x 20 mm M29W640FT TSOP NOR. Photograph is not calibrated dimensional metrology.
- The 2024 sibling teardown reports BSI BS62LV1024STI-70, also 128 KiB 70 ns SRAM, small type-one TSOP. https://www.beyondconsoles.tk/2024/08/edgb-pro-everdrive-klon-fur-game-boy.html
- BSI datasheet (April 2001 rev 2.2), p1 and p8: 128 KiB, dual chip enables, 70 ns, data-retention capability and small TSOP package. https://www.farnell.com/datasheets/4676.pdf

## Development implication

Both revisions have the same memory *class* and capacity; 2023 owner U3 likely uses Winbond rather than BSI. Capacity makes a 32 KiB SRAM shadow and staging mathematically possible, but battery backup means SRAM is not necessarily volatile on power-off. Part numbers do not prove the CPLD mapping or independence of OS staging from save SRAM. Do not treat a nominally read-only filesystem operation as avoiding cartridge register stores.

Searches for exact W24L01Q and Game Boy/EverDrive/PRO MAX yielded no public exact board driver. No physical actions, no new firmware. Preserve owner captures and R32 gates.
