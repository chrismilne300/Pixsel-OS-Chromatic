# CHR-R43 — bounded sector exchange and Magic Trick validation reuse
29 December 2026. Host-only; no physical access, no firmware image, no deployment.

## Exact source and storage topology

Magic Trick beta.40 commit 9dc18ecb9a589351354b14075f31cc36bcf046de, https://github.com/agentichunter-blip/magic-trick/tree/9dc18ecb9a589351354b14075f31cc36bcf046de. Source IDs retrieved at pinned revision; cart_bulk.c/h independently Git-blob-verified before compiling test extract.

| Source | Git blob SHA1 |
|---|---|
| mcu/main/cart_link.h | 296a517b7bf7a970ba351f097389f1ced70da3e9 |
| mcu/main/cart_link.c | 01a6bce6563aced5302b4876fee2f5fa5377dcb3 |
| mcu/main/cart_bulk.h | 2feef686aec26ea6f39d25ba880142be9de36eec |
| mcu/main/cart_bulk.c | 750de0021ed06955f024bdeb113867832241decf |
| fpga/esp32t/src/rtl/BSP/cart_maintenance_engine.sv | e141df2106b7e4b4f1b2cc832ada313f7e1ee351 |
| mcu/main/cart_store.h | be0cdae0898b03403e40ab77996bc0551c0d686d |
| mcu/main/cart_store.c | 5eb7405585f76843a2a4d9dbae104e0b60cbcd30 |
| README.md | 159800b24da87ed004f73f7cae000e1764fe2dd5 |
| installer/README.md | 534d02acf3f62d16b06c3cedafbd99bef9dc38a7 |
| docs/recovery.md | e19763d2f8ccbf3f45be97af9abdfc54e691427a |

New source finding: Magic Trick's /cart/ VFS cannot be the Kaico SD provider. cart_store.h:3–24 describes proprietary MAGICTRICKCART01/02 directory blocks at linear MBC5 NOR offsets. cart_store.c:183,196,230,292–310,350–394 validates those directories and delegates to CartBulk_ReadCart. Its cart entry/release uses maintenance wrappers; CartBulk_ReadCart performs mapper stores (cart_bulk.c:1022–1047); CartBulk_CartExit does too (1011–1019). Read-only VFS does not imply safe physical bus access. Upstream installer reports hardware cartridge tests on MR.TETRIS, not Kaico. Its internal SD service is a separate storage path. Prior R42 found 1024-byte sequential cartridge reads and overloaded read operations that write NOR/RAM. Neither provides 32-bit LBA/512-byte Kaico SD sector reads.

## Actual reuse of upstream validation

test_upstream_qspi.py verifies two exact Git blobs and compiles unchanged functions from pinned cart_bulk.c: Crc32Byte, BlockCrc32, ReadLittleEndian32, ValidateVirtualQspiResponse, ValidateQspiResponse (lines 76–107,210–244). Host shim implements ESP ROM CRC chaining using upstream CRC byte helper; no ESP/QSPI/RTOS/USB/network/device code executes. No upstream source copies published; preserve GPL-3.0 obligations if distributing derivative.

12/12 actual C checks passed. Normal validation checks metadata, 8-bit sequence, selected-header/payload CRC and optional expected CRC. A coherent old frame remains valid with matching 8-bit sequence/no media identity. Virtual helper checks header only (changed payload passes that helper); complete upstream virtual block path additionally double-reads and compares (lines 448–497), so this is not a claim that full reader accepts changing payload. R43 adds stronger fixture identity and sequence checks.

## New sector framing

sector_bridge.py implements single non-reentrant synchronous fixture session, no physical I/O or hardware opcodes. Host fixture callback supplies existing R40 32-bit LBA /512-byte-sector interface. Request/reply magics are independent from Magic Trick hardware. Big-endian header: magic 4 B, version 1, operation 1 (only read), reserved/status 2 (zero), fixture ID 16, epoch 8, serial 8, LBA 4, payload length 2; CRC32 4 covers entire message. Request 50 bytes; reply 562 bytes with sector. Overhead 100 bytes per sector (19.53% of payload), not a throughput measurement.

Require matching ID/epoch/serial/LBA, no duplicates, no wrap, no replay, out-of-order or stale replies, invalid geometry/length, corrupted payload or partial sector. Close on failure, no retry after timeout including after backend callback ran. Session harness must assign distinct media-id/epoch for distinct fixtures; CRC is not authentication. Model does not support concurrency, actual transport deadlines or enforce callback provenance; callback must use immutable host fixture only. Timeouts injected, not physical. No serial/network transport implemented.

20/20 Python checks passed. Example: FixtureSession(b"0123456789abcdef",1,0,lambda lba:bytes(512),qualification="fixture"), SectorClient(session).read(0). No physical labels accepted by constructor.

## Other open-source search (not compatible protocols)

- krikzz/gba-ed-pub at addb513a8de0b43bb2e9e8a7059478a0893b309a, README Git blob efb1278218f2d57c6f7b99c3194a38b8279a0ce9. GBA-mini sample reads first disk sector, different CPU/bus/controller; not a Kaico register source.
- zephray/NekoCart-GB at cb0c3e178b5d681ed95fdb92aa37d957807f8fb9, readme.md blob 62e0b61db409db690d6b3c55cbcd5c33e390a253. Xilinx MBC and NOR/SRAM; not Kaico CPLD SD decode.
- konsumer/dkart at d991415de5d58a4ea41ccaf018016df5092277f0, README.md blob a7209d7a0d2731ea1c167c3f12eb7ed3018da34b. ESP32 SD alternative hardware; README lists SD/menu work TODO. Not compatible drop-in.
- https://shinyrelay.com/ describes wireless link and app transfer, requires custom firmware; not a stock-firmware Kaico FAT32 bridge.

Bounded search does not prove absence of other work. No matching publicly qualified Kaico/EDGB classic SD driver found beyond project's recovered routines. No alternative firmware installed.

## Physical gate and next step

Prior R29/34/37 modeled Kaico SD reads require controller command stores; read-only media does not mean zero bus stores. No currently qualified mode/re-entry or safe physical peripheral mapping. Future: qualify exact existing stock OS mode/re-entry, controller and safe release; then existing native routine via reviewed WRAM/provider and compare a known sector against independently copied card image; only then expose verified sector replies to R40 FAT reader and Pixsel Link. Stock firmware intact. No unknown physical bus writes or live saves authorized. Passive observation or authenticated stock original may establish transition. If zero bus stores permitted, live SD controller access via this route may be impossible.

## Reproduce
python3 test_sector_bridge.py
python3 test_upstream_qspi.py /path/to/pinned/magic-trick

32/32 new host checks across logs. No hardware testing.
