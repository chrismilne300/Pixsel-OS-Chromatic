# R26 synthetic reference gate

Host-only Python integration, **not physical Kaico verification**. No device I/O beyond the supplied synthetic single-sector CPU callback. Each logical sector read invokes the callback twice, requires identical 512-byte results, CRC32 equality against a synthetic snapshot, and a full byte-for-byte match against that snapshot. The caller receives no bytes on any failed check; the session is thereafter invalidated and the callback cannot be called again. There is no write API and no caching.

```python
from gate import VerifiedProvider
gate = VerifiedProvider(cpu.read_sector, approved_metadata_sectors, capacity,
                        expected_reference_sha256=fixture_digest)
catalogue.page("", 0, gate, capacity, 1)
```

The reference map must be captured separately from the returned CPU buffer; reference keys form the allowlist. Optional expected SHA256 pins a canonical snapshot (domain string, LE32 capacity, LE32 number of entries, sorted LE32 LBA + full 512-byte sector). Fresh read sessions require a new instance; raw-call budget is 1024, pair budget is at most 512 logical reads. Independent callback invocations do not imply independent physical / electrical transport: all current inputs are offline fixtures. The CRC used here is host-computed CRC32, **not** any claim about a physical Kaico CRC16 or trailer.

## Reused prior architecture

- R19 branch head `3cb8f3dad799504ea7b9a1a39a5132a9fc0b55a8`, `research/chr-r19/paired/README.md` blob `c63db9a5b76a57a12ee091f3076136406f14e8ba`, `r19_provider.c` blob `e461a978e80bc7f5fe1b976e6b12c2617386e033`, `r19_provider.h` blob `a6918e5c615df758f3b5b7e86a90701d8d106fea`. This host implementation reproduces its strict range/allowlist, full paired compare, 1024 raw read ceiling, fail-close and no-write design; the original C implementation is not claimed as the running Python gate.
- R21 branch `dev/chr-r21`, `research/chr-r21/diagnostic/README.md` blob `b8232cadb6175d1085cd3936433429e8617f29b7`, `r21_gate.c` blob `e892eca7ca631a11f0de4bd40e1fe37949c35429`, `r21_gate.h` blob `ad78b950d438a8cb4d425b8a256494e4ed6beb29`. The known-sector gate compared two full sector reads, then CRC32 and separately encoded reference bytes. R26 extends that pattern from one known logical test sector to every approved synthetic metadata LBA.
- R25's single observed trailer byte leaves real card wire CRC/framing unqualified. R26 must not interpret this host CRC32 as a verified electrical trailer. Physical entry mode, physical sector access, write safety, and actual cartridge SD provenance are not established here.

## Run tests

```sh
python -m unittest -v test_gate.py
```

The synthetic reference cannot establish that a live cartridge is delivering genuine media sectors. A separately qualified read-only device transport, distinct hardware observations, and suitable before/after checks remain mandatory before enabling any physical directory listing or filesystem transfer.
