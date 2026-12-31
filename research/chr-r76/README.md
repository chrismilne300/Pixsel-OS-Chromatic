# CHR-R76 — revised isolated identity candidate, compiler-only

R75B owner report confirms stock 18.14 before, immediately after an observed
stock reload, and after unplugged normal boot. No further routine stock reload
or empty-slot scan is requested. Recovery from a different SRAM configuration
remains unproven.

R07 actual pin audit found seventeen direction differences relative to stock:
sixteen cartridge address pads became I/O, and CART_AUDIN became I/O with
additional electrical attributes. R76 takes the pinned stock cartridge
interface (Git blob 3c57ff59b16706f2a5bf4474582ebc7b3d554170), restores the
stock directions and removes the fork-only drive ports. All 91 port groups
(125 bits) match the pinned stock top declaration; CST remains unchanged
(blob 5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c). Power and control-shifter
enable are hard zero; the core sees no cartridge data or readiness. Address
is driven to idle as on stock; the audio pad is input only. Both board straps
must still be checked against actual P&R reports, no physical qualification
is claimed.

R07 synthesis separated its inhibit terms across opaque USB controller/PHY
internal nets. R76 explicitly adds active-high PHY_RESET, preserves six gate
nets using syn_keep, and asynchronously latches inhibition across a stopped
pClk, releasing only after two consecutive idle edges. The actual post-fit
netlist must prove the intended shared inhibition; a synthesis attribute is
not evidence by itself. Retain the previous exact SDC correction; no new
timing exceptions. Review all timing, including recovery/removal. MCU enable
initialization is now in an internal register rather than on a port.

Native stock display QSPI/PSRAM and charger wiring are retained. Stock MCU
display transfers 45*1024 bytes (addresses x*1024, 0..46079, below the
framebuffer at 0x10000). The source also shows queued arbitration and potential
unbounded PSRAM read wait; this is not a proof of CDC, timeout, or electrical
closure. QSPI is not a configuration-flash programming route in the examined
design. Do not modify that native display path or add false paths to merely
silence reporting.

Independent identities: USB product PIXSEL R76 ID (DEBUG), bcdDevice 0x0276,
EP6 PIXSEL-R76-ID, FPGA debug 0.8, expected USERCODE 50585276. Security and CRC
remain enabled as in the pinned project. Candidate configuration identity
must be checked against the resulting generated file. Gowin UG714 documents
security restrictions on readback; Gowin programmer documentation describes
read code/status operations, but compatibility and actual readout are not
qualified here. Pinned openFPGALoader CLI read-register support is documented
for Xilinx, not a verified Gowin usercode read. Do not infer full readback
equivalence or disable security. A later hardware gate needs a qualified
load/recovery path, actual status/CRC/DONE evidence and independent identity
observations; if full readback is mandatory, stop and qualify a separate
fixture/verification approach.

R09 package is compilation only; CHR-R77 is the owner's disconnected Gowin
run. No hardware call or firmware installation, no new timing exceptions,
no programming commands. The extracted RTL simulation is not opaque USB IP,
actual P&R, or electrical proof. All USB03–08 remain blocked pending actual
build review and explicit hardware qualification. Prior R07 candidate remains
unapproved and retained unchanged.
