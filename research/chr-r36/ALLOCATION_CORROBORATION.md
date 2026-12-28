# Hardware layout corroboration — R35C / R36

The existing physical photo of the passive cache viewer shows two short aliases (PXR17P.GB and PXR35C.GB, confirm exact release label against source). The viewer only reaches the listing after comparing six bytes of the owner-layout variables C15A..C15F with D6A2/D4A2/C4A2 (little endian), additionally checking directory count and cache tag. Hence the three owner-layout pointers exist in physical WRAM on the tested boot, which is new corroboration independent of the earlier C000..C0FF CRC. This does not demonstrate the boot ROM capture is intact or the stock loader accepts an SD overlay.

The accompanying script compares the existing local owner capture and the separately recovered vendor ZIP entry. It asserts the exact machine-code operands in allocator initialization and mount allocation calls, then derives the pointer values. The storage offsets and allocator bases are demonstrably different. The PASS receipt is offline-only; it cannot be used as a new physical test result.

| Item | owner capture | vendor ZIP entry |
|---|---|---|
| Startup allocator seed | 4B7C | 490E |
| Counter address | D979 | D856 |
| Allocator entry | 4CC4 | 4A78 |
| Heap base | C179 | C056 |
| Mount address | 1505 | 10E1 |
| Pointer locations | C15A/C15C/C15E | C036/C038/C03A |
| Derived pointer values | D6A2/D4A2/C4A2 | D57F/D37F/C37F |

Both variants reserve 0xD7 and allocate 0x200, 0x200, 0x1000, using identical algorithm shape but distinct addresses. The release test on physical hardware is specific to the owner-capture layout, not the vendor archive layout. Never install the vendor ZIP on the evidence of similar code structure alone. No claim of GBOS loading, privilege or mapper protocol qualification is justified.

Reproduce: `python compare_alloc.py 'Flashmaster Pro.gb' 'Kaico-GB-GBC-Flash-Cart-Firmware(1).zip'`. Files must match exact SHA-256 values in receipt. The script contains only short instruction-pattern assertions, reads input files, and outputs a report; it is not a firmware installer or a test ROM. No need to provide proprietary binaries along with this report.
