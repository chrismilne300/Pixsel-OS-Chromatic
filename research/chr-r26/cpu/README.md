# CHR-R26 CPU-sector provider (fixture only)

Reuses the CHR-R25 composed placement and fast-read transport from repository revision `d32ad2a70aea89f58e9f95b546c3bcf34dfe8bf8`; it is not a firmware image. Build only in RAM using the owner-provided Kaico archive with SHA-256 `c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455` (not included). Tested with SameBoy shared library SHA-256 `314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c`.

Run from the folder containing `cpu_provider.py` and `test_cpu_provider.py`:

```sh
python test_cpu_provider.py /path/to/owner.zip /path/to/libsameboy.so /path/to/pinned/repository > cpu.raw
```

Parse first JSON value if SameBoy appends its debugger message. The exact upstream scripts are read and SHA-256 verified from the repository tree; the R25 builder checks its earlier source pins. The source callback is an offline fixture only. Run without Python optimization (`-O`) so assertions execute.

```python
provider = CpuSectorProvider(archive, lib, prior_root, fixture_sector_reader)
payload = provider.read_sector(lba)
receipt = provider.records[-1]
```

The CPU executes actual recovered caller at 0x0E5F and composed fast command at 0x0B0F. An isolated RAM-backed model starts each call with pre-set SDHC mode and inactive cursor. Reads are served by decoding the command actually sent by the CPU, not directly from the requested LBA variable. Fixture source selects the resulting sector; CPU copies exactly 512 bytes to WRAM. The byte-for-byte observed WRAM data is returned only on the caller's successful status. All bus writes are trapped and blocked by the emulator callback; WRAM-only stores are allowed. Records report blocked cartridge writes separately from effective writes (zero). `packet_lba` records the address decoded at simulated command response; it is absent for incomplete or unresponded transmissions, but their exact TX bytes are recorded.

10 regression cases passed:

- 4 exact copies with LBAs 0, 17, 0x12ffffff and 0xfffffffe.
- 65,536-poll command TX and RX timeout faults: caller D2, no copy, cursor and guard preserved.
- 65,537-read data token timeout: caller D3, no copy.
- Nonzero command status: D2, no copy.
- Corrupt payload: caller reports success on intentionally flipped byte; raw provider returns corrupt CPU data. **Independent payload-integrity verification must reject this case.**
- Fresh successful call after faults.

No ROM is written to disk or exported. No physical hardware I/O, firmware qualification, initialization, persistent protocol state, native wire CRC, native FAT parser, media write safety or save integrity is proven. The provider deliberately uses a fresh independent transaction per LBA and an artificial response/data stream. A consumer must apply a separate integrity gate before exposing the raw returned bytes to the filesystem parser. This is host-side emulated integration research, not a testable Kaico build.
