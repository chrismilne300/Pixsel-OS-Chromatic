# CHR-R51 — independent stock-map acquisition candidate

2026-12-29. Parent 3c8e66c7110ed08b0c36246af05c8dda48d4265d (R50). User asks to continue the existing driver, not make another cache browser. No physical device access, ROM output, FPGA image, command sender, mapper write, save modification or card write. No physical sector acquired.

## Why this checkpoint exists

R50 already connects the exact recovered stock reader to the existing integrity gate and catalogue (572 accepted *modeled* sectors). The unresolved problem is real hardware mode entry and physical decode. A missing prerequisite is an independent reliable stock-map acquisition: the only owner 32 KiB dump had a GB Operator integrity warning. R37/R44 show the native menu loader writes unknown physical planes, not an established RAM-only overlay. An ordinary game launch is not a safe stock-mode execution route. R49 rules out the existing stock USB CDC as a generic cart bus.

## Potential alternative using existing equipment

Revisit R38 Cart Clinic, specifically the publicly documented raw read command, not the higher-level verify/backup/flash functions. Source pinned to kingbootoshi/chromatic-cli a637538ca326df6c8f9483b46426368e5ad62c02:
- [Protocol](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/PROTOCOL.md), Git blob cdcce2b5ad485bd22cfd727acbed750fcd27e8a4.
- [CLI](https://github.com/kingbootoshi/chromatic-cli/blob/a637538ca326df6c8f9483b46426368e5ad62c02/src/chromatic_cli/cli.py), Git blob 807070dde20de227aa9e41201beb580ab67337b4.
- R38 already found aliased address echo acceptance in existing upstream read_bytes. This checkpoint adds a standalone **offline** verifier fixing that evidence issue; it neither imports nor invokes the original CLI, and cannot open a serial port.

Raw fixed-map reads of CPU ROM addresses 0000–7FFF, without mapper selection, could independently compare the two 16 KiB CPU windows visible during a properly qualified stock mapping. This is not reading all 8 MiB of NOR, isn't a physical recovery image, and isn't reading SD sectors. The separate Cart Clinic FPGA image is described as SRAM-loaded and nonpersistent, with normal flash reloaded on reset. That statement is upstream's report, not certified behavior on the owner's console. Power and reset behavior may alter the mapping; FPGA load/reset are device operations. Cartridge decode may differ under Cart Clinic; raw read opcode alone does not prove no unexpected device side effects. No exact Kaico hardware compatibility established.

Do not use upstream verify-ROM, backup-save or any flash operation (they may write mapper registers), and do not read the BExx/BFxx apertures: even some reads may clock the card. Do not load alternate FPGA images or touch the physical device under this checkpoint.

## New offline validator

clinic_capture.py accepts two complete externally supplied chronological request/reply records of fixed ROM-space reads. Requires exact full 16-bit echo, exact count, ordered addresses, opcode read only, zero reserved request byte, two identical maps, and rejects constant bus data. Compares both 16 KiB halves against the private owner capture; reports counts/hashes only; no binary exports. Matching data is not proof of independent acquisition; provenance is external. Actual hardware, recovery and SD qualification flags always false. No hardware API, transport, reset, retries, command transmission or export in module.

Run: python test_clinic_capture.py > receipt.json

Actual local Python execution: 16/16 synthetic packet cases passed (including aliased echoes, writes, short/reordered replies, inconsistent captures). Test map is invented; receipt must not be interpreted as device evidence. Owner reference SHA256 separately verified locally as 2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd. No proprietary bytes published. A complete packet record is 131072 bytes in each direction per map; capture ordering, boundaries and no other commands must be independently demonstrated.

## Next decision, not authorized by this checkpoint

If Chris separately approves investigating a temporary alternate FPGA mode, before any physical use qualify the exact Cart Clinic image provenance, stock FPGA recovery method, MCU/USB/power behavior and cartridge mapping, and verify the raw-read-only acquisition path without the Kaico/live SD or live saves. Establish whether it actually preserves the physical cartridge map and prevents write strobes. Stop if unqualified. Only then consider an independent Kaico map comparison. This is a potential route to better driver/recovery evidence without additional analyzer purchases, not a substitute for independent physical controller decode/CRC evidence. If alternative FPGA operation is unacceptable, continue waiting for precise Kaico vendor mode/recovery documentation or separately qualified passive hardware capture. No new GB test ROM is justified yet.

Existing MGR-GB-OS and X-series drivers remain incompatible/unqualified on this exact model; community GBOS variants do not establish physical write isolation. Keep R50 driver and Pixsel Link contracts unchanged. No direct sector access or wireless transfer is qualified.
