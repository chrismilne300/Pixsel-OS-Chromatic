# CHR-R63 - reused driver tests and diagnostics R03

30 Dec 2026. Owner installed Gowin EDA 1.9.12.04 and awaits licence. No need to share licence contents. R02 FPGA ID and stock boot are owner-confirmed, not repeated here.

## Actual offline execution
R46 sector gate 18/18; R48 passive SPI 17/17; R43 transport framing 20/20. Ten original blobs SHA1-verified, original catalogue43 rebuilt with matching SHA256. One R46 case audits prior CPU receipt. R50 native provider remains preferred (prior model 572/578 accepted); fresh CPU replay blocked by missing private owner.gb and pinned libsameboy.so. No physical sector evidence.
FPGA source manifest: 9/9 tests; Tcl mock identical to R60 (87 enabled files, 54 options, exact target GW5A-EV25UG256CC1/I0 rev A). No synthesis or bitstream. See fpga/README.md and receipts.
R03 PowerShell self-tests authored, no local PowerShell runtime. Windows CI pending. No hardware calls in R63.

## R03 diagnostics
U retains original R02/R01 exact scripts. G checks compiler metadata and default licence presence only; no licence contents, validation or compiler execution. Baseline 1.9.12.03 vs installed 1.9.12.04 requires requalification. O compares existing 512-byte local files, computes MBR/FAT32 root LBA, hashes references and optionally compares candidate. Copy files to PC system drive; no physical disk read or capture acquisition. Provenance unverified; sd_sectors_read is always zero.

## Physical stages remain locked
03: exact compile and timing/CDC/idle/power safety, separately approved empty-slot volatile load and recovery. 04: repeated Kaico ROM-only acquisition. 05: qualify R47/R49/R50 mode entry and physical decode; bounded waits/cleanup, complete wire CRC and independent same-card reference; first physical request LBA0. Read-only sector commands still require controller stores. 06: R44/R43 existing FAT32 catalogue, no partial rows on failure. 07: read/extract only through validated provider. 08: Pixsel Link real transport qualification before SD writes. No automatic unlock. No stock firmware changes. Zero physical sectors.
