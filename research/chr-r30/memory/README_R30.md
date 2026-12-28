# CHR-R30 native DATA layout qualification (independent pressure test)

Reuses CHR-R28 memory_test.c, replay_memory.c and exact generate_art.py from revision d3190f56c5c0c81ed492ea83ffdfa7250b368850; art uses Pocket Milo UI07Z exact shelf.py (SHA 8c5ba298e90331cde1c04ace4f0004d320a9b9ceaa8990690b7ca3786539ca8a) and assembler.py (SHA cc51e9c8b8bdc1d2216ff0552b011f8bd7e9b154f1216a97df5f550f6e175848).

The capture-derived driver cursor/mode moved to C125–C129; the emulator bridge owns C1F0–C1F2. The previous R28 linker DATA at C100 is no longer compatible. Both tests allocate OAM at C800; new test seeds all 512 bytes C000–C1FF and 2976-byte receipt region D000–DB9F and checks 1168 bytes of static pressure (the prior full menu DATA size), plus actual GBDK runtime globals.

Positive candidate DATA C200–C6A0 (1185 bytes, static pressure C211–C6A0). Negative control DATA C100–C5A0 aliases driver memory; to preserve the negative control's runtime, it skips reserved seeding/checking for C100–C11F only, before seeding the static pressure. C125–C129 and C1F0–C1F2 still tested. Both run 64 native sprite updates, actual VBlank DMA, and OAM shadow comparison using pinned SameBoy CGB-E. Test ROMs are local emulator fixtures only, not deployable.

Run with exact GBDK archive (SHA in receipt) and extracted package:

    ./build_r30_memory.sh GBDK_ARCHIVE GBDK_ROOT SAMEBOY_CORE LIBSAMEBOY_SO UI07Z_ROOT

The audit checks linker map range, pressure start, OAM symbol, guard/cursor/selectors/receipt/pressure checks, SP and per-address write counters. Independent A/B result: old DATA causes 224/480 tested reserved bytes damaged, including 5/5 cursor/mode and 3/3 selector bytes. New DATA preserves all 512 reserved bytes; both 160-byte real hardware OAM matches, receipt/pressure guards unchanged, minimum SP DFDE/DFD8, 133/1220 DMA events at C800, zero cart/serial writes. Events differ because old short-circuit failure check is cheaper than full successful pressure validation.

**Scope:** this qualifies the candidate RAM arrangement only under the measured standalone pressure test. The integrated catalogue must independently prove actual linked DATA <= C7FE, OAM C800–C89F, preserved driver cursor/bridge workspace and safe stack at runtime. No physical device operations; no SD traffic, no hardware-write safety conclusion, no live directory listing, no ROM publication.
