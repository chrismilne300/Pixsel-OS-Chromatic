# CHR-R64A — exact Gowin CLI compatibility correction

31 December 2026, owner-provided R04 report and logs. Git for Windows
2.56.1.windows.2 installed after original git_inventory failure.
Second R04 attempt verified 89/89 pins, all source checkouts and
manifest, launched exact owner compiler with SHA256
585c12968550a960d1021287742672ff9d6bbeaee5623f6811dfc1f907a4af41.
Gowin registered 84 source entries and reported current device
GW5A-25A / GW5A-EV25UG256CC1/I0. CLI terminated exit 1 on
`unknown option: -gen_text_timing_rpt` while sourcing build_options.tcl.
No run all, no generated artifacts and 0 device calls.

R04A is compile-only. After all original stock pins pass, it checks
the original build_options SHA256 and the explicitly false value
Generate_Plain_Text_Timing_Report in the already-pinned process config.
It removes exactly that single option entry and checks the resulting
SHA256. All other options, source, constraints, device and run all command
are identical. It admits only the exact compiler hash reported in R04.
Any additional unknown option or failure stops; no general fallback.
No statement that omission changes timing closure, nor that synthesis
has succeeded. Timing reports still need review if build succeeds.

Actual local Tcl mock reproduces the original unsupported-option failure,
then runs 84 source declarations, 53 options, exact device and one run all
on the patched script. Unmodified reference has 54 options. Windows
PowerShell synthetic checks pending at publication. Owner's actual
compiler has not yet run R04A.
