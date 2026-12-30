PIXSEL OS - CHROMATIC DIAGNOSTICS R03
Windows PowerShell 5.1. Extract to a new folder and run Start-Diagnostics.cmd.

U: opens the unchanged R02 inventory/FPGA ID menu. Within U choose A
for passive inventory or F for the already-qualified one-time empty-slot
JTAG ID scan. All R02 safeguards remain. No programming flags.
G: offline Gowin installation/licence preflight.
O: compare existing, owner-supplied binary capture files only. Supply
absolute filenames on the PC system drive containing exactly 512 bytes for reference
LBA 0, partition VBR and first root sector, then select candidate LBA
and candidate file (or Enter for reference-only report). MBR requires one primary FAT32 partition with 512-byte
sectors. Unsupported geometry is rejected. The helper calculates FAT32
root LBA and compares the chosen files byte-for-byte with SHA256. It
prints/saves JSON under %LOCALAPPDATA%\PixselStudios\ChromaticDiagnostics; no new file written to SD or cartridge. It does not read
physical disks, acquire sector captures, enumerate ROMs, or prove the
capture provenance. Reference-only mode is available if candidate files are not yet available. If no reference files exist, skip O.

No USB03-08 physical stages authorized: FPGA load, Kaico ID, SD sector,
ROM list, extraction, transfer all remain locked. No change to stock
firmware. Offline self-tests are fabricated buffers, NOT hardware proof.
SelfTest runs offline test functions plus retained R01/R02 self-tests
(and G preflight self-test). Windows PowerShell execution is pending if
no Windows runner receipt is available. No internet activity needed.
