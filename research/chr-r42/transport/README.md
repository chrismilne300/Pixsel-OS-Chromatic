# CHR-R42 transport compatibility and denial gate

**HOST-ONLY SOURCE AUDIT + CONTRACT TEST.** No physical transport, no serial
port, no firmware or save write, no live Kaico read, no deployable ROM.
The Magic Trick maintenance access path is useful groundwork but is not an
SD sector reader for this cartridge.

## Provenance

Magic Trick beta.40 source commit
`9dc18ecb9a589351354b14075f31cc36bcf046de`.
Git blob SHA-1 (including Git blob header) independently verified against
GitHub connector:

| Upstream path | Git blob |
|---|---|
| mcu/main/cart_link.h | 296a517b7bf7a970ba351f097389f1ced70da3e9 |
| mcu/main/cart_link.c | 01a6bce6563aced5302b4876fee2f5fa5377dcb3 |
| mcu/main/cart_bulk.h | 2feef686aec26ea6f39d25ba880142be9de36eec |
| mcu/main/cart_bulk.c | 750de0021ed06955f024bdeb113867832241decf |
| fpga/esp32t/src/rtl/BSP/cart_maintenance_engine.sv | e141df2106b7e4b4f1b2cc832ada313f7e1ee351 |

Prior Pixsel CHR-R40 repository commit
`92342ade9d286b586bf3d270d1bf69c811efec0e`, archive SHA256
`bfe9d41ead749542827f6b19b64cb4df32540e4fa0ea886f64aacab89f2479e1`.
Prior `chain.h:14` contract is `uint8_t (*PxSectorRead)(void *ctx,uint32_t lba,uint8_t *dst)`
with 512-byte sectors; prior native scanner README reports 90 successful
offline CPU/replay cases with synthetic sector providers, including FAT EOC correction.
No private capture included with this deliverable.

## Source audit: what can be reused

- `cart_link.h:8–17` defines 8 operations, Ping=0, Enter=1,
  ReadBlock=2, Write=3, Exit=4, Ack=5, ReadRange=6, WriteReadRange=7.
  The bus address is 16 bits, data is 8 bits. Neither is a 32-bit SD LBA.
- `cart_maintenance_engine.sv:148–153, 384–428, 706–764`: READ_BLOCK
  samples 1024 sequential byte addresses; address wraps are rejected.
  Normal READ_RANGE values 1..16 also stream 1024-byte blocks with sequential
  addresses. No one-byte, repeated address FIFO read or sector command API.
- `cart_maintenance_engine.sv:358–382, 449–475`: ENTER bit 1 switches
  to internal SD streaming, not external cartridge SD; READ_BLOCK refuses
  that session. A separate 0x84 source-defined branch is SD-session event
  plumbing, not a Kaico SD command.
- `cart_maintenance_engine.sv:477–507, 789–825`: READ_RANGE is overloaded;
  0x82/0x83/0x85 on the aligned 0x4000–0x7FFF window go to NOR-program
  states; 0x80/0x81 on A000–BFFF go to RAM-write states. NEVER assume the
  operation name means read-only.
- `cart_maintenance_engine.sv:529–593`: WRITE_READ_RANGE performs a physical
  auxiliary write before sequential reads. `cart_link.c:100–116` invokes
  this with the normal three-attempt retry policy. Retrying a non-idempotent
  controller operation without exact device semantics could duplicate it.
- `cart_bulk.c:999–1020`: CartEnter pings and validates cartridge-present
  bit, not Kaico identity. CartExit writes 0x3000=0 and 0x2000=1 before exit.
  `cart_bulk.c:1022–1048`: ReadCart itself also writes these mapper addresses.
  Do not use these wrappers for a Kaico zero-physical-write diagnostic.
- Raw FPGA ownership transfer and release are not proven safe on Kaico by
  this audit. A read strobe can have register/FIFO side effects depending
  on hardware. Unknown addresses must not be probed indiscriminately.

## Required compatibility bridge

FAT scanner receives verified 512-byte sectors via existing PxSectorRead.
A future Kaico provider must resolve mode identification, electrical ownership,
reentry/release, controller registers, SD initialization/addressing, exact
FIFO semantics, status polling, bounded timeout and writes classification.
Any controller bus write (even volatile command/register writes) remains out
of scope for this host-only milestone. The current source does not prove
that the stock-loaded game mode exposes those registers, or that a Kaico
GBOS override is accepted. Do not map an LBA to a 16-bit cartridge address
or truncate the 1024-byte aperture and label it a sector.

The included `test_contract.py` models operation classification and fixture
sector provenance; it never serializes or dispatches a real bus packet.
It refuses all non-fixture sources and identifies precisely why the current
Magic Trick maintenance protocol cannot substitute for a sector provider.
It is a host contract, not FPGA simulation or hardware qualification.

Run `python3 test_contract.py` for tests. Run
`python3 test_contract.py --source-root /path/to/beta40/checkout` to verify
the five pinned Git blob hashes before the tests. Do not redistribute the
recovered source with this report; fetch it from upstream for verification.
