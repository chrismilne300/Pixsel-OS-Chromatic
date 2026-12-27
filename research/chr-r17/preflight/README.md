# R17P stock game launch residue preflight
See [report](../../../docs/CHR-R17P_KAICO_BOOT_PREFLIGHT.md) for scope, exact inputs and test evidence. No cart SD reads or writes. Never use this as GBOS.

From repository root, stage the already qualified dependencies:

```sh
cp research/chr-r12/romtest/source_a21/build_fixture.py research/chr-r17/preflight/a21_build_fixture.py
cp research/chr-r15/milo/milo_tiles_A0_FF.hex research/chr-r17/preflight/
cp research/chr-r15/milo/milo_font_native.json research/chr-r17/preflight/
cd research/chr-r17/preflight
python build_pxr17p.py
python test_pxr17p.py /path/to/pinned/libsameboy.so PXR17P.gb /path/to/owner.zip
```
The owner's firmware archive is required for offline fixture tests only, and is not redistributed. ROM SHA-256: dd12819789e52cca93a28b84809e64c35c6e4c1c05daef3f9d0f0230c2580674. Match is corroborative, not an authorization for register access.
