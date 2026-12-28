# R35 – native FAT32 replay qualification (private harness)

This is a software-only native routine replay, not real hardware or an SD driver.
No ROM output, physical device access, SD writes, save writes or cartridge register writes.
The owner capture is an external input and must not be bundled. The SameBoy shared
object is also an external, content-pinned input.

Reproduce:

```
python3 replay.py '/workspace/scratch/558ac04613fa/upload/Flashmaster Pro.gb' \
  /workspace/scratch/f4aaede8af8f/emulator/libsameboy.so > receipt.json 2> run.log
```

The harness checks SHA-256 of both files before doing any work. It runs the actual
stock LR35902 allocator, FAT32 mount, directory scan, FAT chain and record materializer
from an execution callback, intercepting **only** the lower-layer sector provider at
`1283`. The machine sees synthetic read sectors rather than a real SD card, so no
hardware protocol compatibility is proven. It prohibits non-WRAM CPU writes and
unapproved reads and fails closed. The synthetic MBR/BPB identifies a FAT32 volume
with 512-byte sectors, eight sectors per cluster, two FATs, root cluster 2.

Six scenarios pass: normal root with SFN/LFN, hidden and volume label filtering,
fragmented root cluster chain, and second-directory-sector D3 failure, on two
SameBoy models (DMG-B and CGB-E). Both normal and fragmented scenario return 0.
Fault returns D3 with partial count 3; wrapper deliberately exposes no names on
error. Fragmented traversal requests FAT sector 96 and directory LBA 1320 (not
contiguous LBA 1304). Directory entries and sizes, attributes, locators are asserted.
Native rows include subdirectories; this is not yet a ROM-only UI.

Stock allocation replay shows pointers C15A=D6A2 (directory 512 bytes), C15C=D4A2
(FAT buffer 512 bytes), C15E=C4A2 (locator array 4096 bytes). C136..C139 caches
last requested directory sector. Cache tag is set before lower read, so it may
not validate data after failures. Prior launch can touch directory/save/config paths;
firmware handoff copies a trampoline into C000..C0FF. Physical WRAM survival and
what directory remains cached on stock launch are unproven.

The test is not a complete cartridge boot, not proof of directory contents on the
user's Kaico, not an emulator UX demo, not a reason to run an unqualified hardware
register sequence. The hardware transport remains the blocking qualification gate.
