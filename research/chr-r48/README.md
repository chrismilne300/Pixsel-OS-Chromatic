# CHR-R48 — passive SD capture verification and catalogue handoff
2026-12-29. Parent 4ccdb3c856d45a58b5ce0959116fb510afc63faf (R47). Research only.

## Why
R47 recovered the stock enable/init/read chain, but a read-only Game Boy ROM cannot establish physical controller mode, wire CRC or a safe return path. R48 adds a way to verify real bytes **once captured** without touching either device from this software. This does not add a Kaico hardware driver, wireless transport or firmware. No physical trace received; no hardware writes or flash, no user test requested.

## Reuse and concrete result
Use existing sigrok SPI decoder (or equivalent) to decode four signals, not a new bit-level decoder. See https://sigrok.org/wiki/Protocol_decoder:Spi . For SD protocol reference see SDA Physical Layer Simplified Specification v6.00 §7.2.2–7.2.3, §7.2.8 (https://www.taterli.com/wp-content/uploads/2017/05/Physical-Layer-Simplified-SpecificationV6.0.pdf) and v9.00 Table 4-24 (https://megaburken.net/~patrik/Part1_Physical_Layer_Simplified_Specification_Ver9.00.pdf); official downloads https://www.sdcard.org/downloads/pls/ . No spec or decoder source redistributed.

The new narrow transaction verifier decodes paired MOSI/MISO bytes for CMD17 and CMD18, including a complete CMD12 termination, and checks 512-byte payloads against wire CRC16 and independently acquired R44 reference hashes. Supports SDHC block and SDSC byte addressing; mode provided externally, not inferred from MBR alone. Rejects missing CRC, bad data, wrong LBA/hash, missing termination, unpaired data, unexpected command/tail. Requires reference-matched MBR and FAT32 partition boot sector before handing verified sector bytes to the **unchanged** R44 Reader + R43 C catalogue. Missing sectors fail closed, no zero-fill and no fallback to image/reference bytes. It does not synthesize stock CPU status/cursor to satisfy R46 gate.

Executed 17 synthetic host test cases: both addressing modes provided 77 unique verified fixture sectors, listed existing fixture catalogue and returned exactly 32768 bytes from ALPHA.GB; SHA256 fcf5c4ef3de6dd98be71e0e41cc319ae36ffc781ae96bbb966f38f62b9fb2014. CMD18 multi-block case yielded 1024 verified fixture bytes. Negative/error cases and unchanged fixture check in receipt.json. All data generated from R42 local synthetic temporary disk, never the user's card. CRC bytes simulated by fixture, not independent actual acquisition. No CPU emulation run in R48.

## Capture format and prerequisites
Normalized JSON object: schema = px48-paired-spi-v1; addressing = block or byte; intervals = array of objects with exactly mosi and miso (lower-case contiguous hex). Each interval is a manually normalized, complete, chip-selected transaction beginning before a CMD17 or CMD18 command frame; includes response, all clocked data, CRC bytes and CMD12 with stuff byte, R1 and ready if multi-block. No CS transition inside an interval. Keep original raw capture separately with hash, acquisition setup, measured timings and channel map, exact board ID and SD card identity. **Do not fabricate or trim unexpected bytes**. Tool is intentionally a restrictive subset, not a general SD decoder; a valid trace using a different CS segmentation, non-FF clock filler or overlap with a mid-block stop may be refused. No proof of actual physical origin, timing, complete boot, absence of writes outside selected intervals, CPU status/cursor, or mode entry; these remain explicit false in output. Addressing needs independent init evidence (OCR/CMD16 as applicable). A normalized selection must not be represented as an entire no-write boot trace.

Obtain a separate R44 reference from a pre-existing regular image of the exact card, not a device node. R44 capture for root/directory/file gives the necessary expected sector digests; if no reference exists for a captured sector the verifier refuses. R44 image acquisition itself is not part of R48; retain reference privately. If catalogue is requested, the capture must contain every sector requested by the driver; MBR/VBR only is insufficient. No real card or trace should be overwritten or uploaded to public GitHub.

## Physical milestone still blocked
- Board-specific safe recovery path and original firmware backup not authenticated; no assumed writes to BF00/BF80 or NOR/SRAM.
- Obtain board-specific electrical/pinout and interposer compatibility evidence before connecting anything. For future separately approved testing, a correctly rated passive, high-impedance no-solder SD interposer plus synchronized cartridge-bus observation would allow correlation of the R47 enable sequence with SPI commands/response. No connection instructions or hardware purchase selected; suitability not established.
- Even stock boot may write to card, flash or SRAM. Need separately agreed safe setup with isolated backed-up sacrificial media and no live saves, plus preservation of original stock firmware; don't assume SD adapter tab guarantees protection. No physical capture operation authorized/performed by this checkpoint.
- First physical acceptance: raw capture showing exact mode entry, CMD18 argument for LBA0 and partition sector (working 8GB card previously reported LBA64), full payload+wire CRC for each, verified against same-card reference; correlate CPU mode/release separately. No custom ROM until physical controller-store safety, recovery and return-to-stock are established. Pixsel Link wireless remains blocked on actual physical transport; do not add a second filesystem or wireless write path now.

## Reproduce (from repository root at R48, using existing files)
Prior source revision: R47 parent above. Exact reused git blobs:
- research/chr-r42/image/fixture_test.py a605df62a063a1545d40b7899b216a5d175f8b15
- research/chr-r43/integration/catalogue43.c 3fb066da3cacebc38fe7b55eeb53709fc2e3c9d7
- research/chr-r43/transport/sector_bridge.py 6da6a716dc4879a7c5a40c61a1504d946463b9e7
- research/chr-r44/reference/snapshot_reader.py 770bb88cf5d742ecbff6ff300652eb83b8eb5051
- research/chr-r46/sector_gate.py 0a413d029c0fa2043d06e7de54d1d6dd37e0622c (contract reference only)

Use R43/R46 original build instructions for catalogue43.so (R40 geometry, chain, list). Existing tested shared library sha256 0fbb1073da3511bf70d56f8521944c9ce9075eb81403681dbe00a4e19553bdfa, GCC 14.2.0; Python 3.12.16.
```sh
export PYTHONPATH=research/chr-r44/reference:research/chr-r43/transport
python research/chr-r48/test_passive_spi.py research/chr-r42/image /path/to/catalogue43.so
python research/chr-r48/passive_spi.py paired.json reference.json
# Optional catalogue from ONLY verified captured sectors:
python research/chr-r48/passive_spi.py paired.json reference.json --library /path/to/catalogue43.so --directory GB
```
No dependencies beyond existing Python and C catalogue. Do not treat the fixture test as hardware qualification. Next action needs genuinely new evidence, not additional equivalent replay.
