# CHR-R29 actual-capture relocation study (offline only)
Input: owner-confirmed GB Operator Playback Backup Game output from failed integrity check (not a qualified cold boot image). Owner-provided C is gbrecomp-generated runtime translation, not vendor's source. It contains overlapping instruction bodies; inspect against the supplied bytes and do not compile/run its source.

Run:
`python map_capture.py OWNER.zip CAPTURE.gb TRANSLATION.c > receipt.json`
Uses regular input files only and has no device, USB, or ROM export path. Do not run Python with optimization. No proprietary binary or C export distributed.

Result: 682 bytes across six disjoint SD-related regions match the archive under explicit normalization of 17 changed 16-bit operands. Three regions (371 bytes) already match exactly. This is a precise relocation result for the local files, not proof of physical register mapping or capture reproducibility.

| Role | Archive | Capture | Length | Operand shifts |
|---|---|---|---:|---:|
| Small transport helpers | 0219–022D | same |21|0|
| Lower transport |03B7–0451|same|155|0|
| General command |0B0F–0BD1|0F54–1016|195|0|
| Start helper |0E22–0E5E|1246–1282|61|1|
| Multi-sector caller |0E5F–0F1D|1283–1341|191|13|
| Stop routine |0FDD–1017|1401–143B|59|3|

The four-byte previous cursor moved from C001–C004 to C125–C128, while initialization mode moved from C005 to C129. The R28 catalogue DATA placement beginning C100 must therefore be reconsidered; a C200 alternative with requalification is recommended. Ready/data/config decode remains BF00/BE00/BF80 in the capture, with status bit 6 in BF00; 0203 SDHC flag unchanged.

The new initialization is not merely a fixed displacement: at 1017 it clears C129 and 0203, calls the previous lower stop helper and 1401, runs dummy clocks, and uses reset entry 14BA and command entry 0DBB before assigning cursor and mode in 122E–1242. Native 03F5 ready poll is unbounded (verified identical archive block and C translated loop); the R25/R28 repairs must be ported to new explicit fixture allocations. Native caller ignores status at the stop call at 12AC, so bounded retries and terminal session semantics must not be bypassed. The old compact helper replacement at 0B0F cannot simply be pasted into the capture, nor can old unused range assumptions be carried over.

No physical device access performed, no physical writes, no claim that this file corresponds byte-for-byte to the resident flash. No hardware test ROM with SD access released.
