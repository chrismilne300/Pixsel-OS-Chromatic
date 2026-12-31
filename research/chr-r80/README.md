# CHR-R80 — vendor programmer inventory and guarded official stock SRAM rehearsal

R79 owner inventory: ZIP integrity validated, three entries, empty help stderr,
CLI exit 0, executable V1.9.12.04 build 2743. Owner report confirms disconnected,
zero device calls and no programming. CLI SHA-256
ca28fe178b04fd99780267787f61b0e0ec3729d579fe237ff454c1a0353e8ef6.
Exact installed help lists GW5A-25A, operation 0 (Read Device Codes), 2 (SRAM
Program), 73 (Read User Code), 74 (Read Status Register), cable 0 GWU2X,
and 2.5MHz frequency. Operation 0 returns ID, UserCode and status according to
Gowin SUG502E Table 4-1; distinct duplicate 73/74 operations are unnecessary.
Not yet a device handshake on this vendor CLI.

Stock exact official v18.14 file length 7,465,794, SHA-256
3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde.
R75B and R78/R79 evidence retained unchanged. Rehearsal requires a single
GWU2X target scan and actual ID 0x0001281B, same exact Windows unit and
cable, stock UserCode 0x1337D00D, documented DONE, security, init and wakeup
flags, hold on errors/erase/edit/flash/bypass/sync retry indicators.
Vendor read codes before and after plus its own program result must pass.
Actual output grammar is unknown for this exact CLI/device; use conservative
parser from documented examples and hold on ambiguity. Program output requires
explicit mode and 100% progress, stock UserCode, raw status and Finished.
The user must separately confirm the single stock SRAM programming attempt
after preflight; persistent one-shot marker. No fallback or automatic retry.
Exact stock file copied/rechecked; no arbitrary firmware or argument inputs.
Timeouts are 30/180 seconds, with termination check and no further commands
on failure. Vendor CLI/DLL internal behavior is not independently audited;
the scope is a documented SRAM operation, not assurance of zero risk.
No extra stock scan after programming; only codes/status. Owner observes
restart and disconnected v18.14 boot. Does not independently monitor USB
transitions during SRAM transfer or verify all SRAM/flash bytes. No physical
rail/strap qualification or proof of recovery from a custom load. Candidate
R76 and CHR-USB03–08 still blocked. No firmware in the rehearsal package.
Owner report and logs are private; no raw inventory/serials published here.

Documentation: https://cdn.gowinsemi.com.cn/SUG502E.pdf (Sections 4.5, 4.6,
4.7; Figure 4-6, Figure 4-9 and Table 4-1)
https://cdn.gowinsemi.com.cn/UG714E.pdf (GW5A-25 status register Table 5-1).
