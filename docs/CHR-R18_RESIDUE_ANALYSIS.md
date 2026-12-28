# CHR-R18 — archived launch-residue comparison

28 December 2026. Inputs: owner photograph and exact owner-supplied original Kaico ZIP. No hardware commands, firmware execution or storage changes. See [physical receipt](CHR-R18_R17P_PHYSICAL_RECEIPT.md).

## Measured experiment

```sh
python research/chr-r18/residue/analyze_r18.py /path/to/Kaico-GB-GBC-Flash-Cart-Firmware.zip
```
Archive and member SHA-256 verified. Reference 05C6–06C5 CRC32 EE9F73DB; photograph 597D9828. Prefix16 3DE6E51B agrees. Every single-byte substitution beyond prefix (61,200) yielded exactly one candidate: offset +0x14 (WRAM C014), reference DF, hypothetical EA. 7,403,520 constant contiguous overwrite candidates yielded only the same one-byte hit. 7,606,285 archive suffix replacement hypotheses of length >=8 yielded zero matches. A separate two-byte collision exists, so CRC does not determine actual contents. Identical JSON receipt reproduced, SHA-256 4c2862b40c41ac71994cf40b6506183d32ab1a23d571065aac449b5fa3d7f0c2. No owner firmware payload published.

Exact static reference maps C014 to source 05DA, operand outside the executed 16-byte terminal relocation stub. The archived helper and stub do not explain a C014 mutation. Distinct installed build or interposed runtime processing unresolved. HL=007C, DE=0008, C=00 are observations, not SD mode indicators.

If another internal-only identity discriminator is needed, compare CRC32 C000–C013 (560D15B2), C014 (candidate EA vs reference DF), and CRC32 C015–C0FF (2FFE7D69). Second block CRC predicted 84439834 vs archive 08C9D920. No cart/serial access or raw vendor dump. Another fingerprint cannot qualify peripheral decode; prioritize supported exact access semantics rather than repeated boot preflights.

Real live catalogue still requires independently qualified post-handoff SD interface or supported stock menu extension. Native FAT32 catalogue is qualified only against synthetic fixtures. No blind BE/BF access, guessed commands, firmware replacements or save modifications.
