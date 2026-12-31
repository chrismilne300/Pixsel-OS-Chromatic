PIXSEL OS - CHROMATIC DIAGNOSTICS R04B / CHR-R64B
31 December 2026

Keep Chromatic switched off and physically disconnected from USB. Extract
into a new folder and run Start-Build-R04B.cmd. Type DISCONNECTED BUILD STOCK.

R04A verified all 89 original inputs but never launched Gowin because
Windows PowerShell 5.1 ConvertFrom-Json rejects the official process
config's case-distinct Show_All_Warnings and show_all_warnings keys.
R04B replaces that parse with an exact case-sensitive check of the
SHA256-pinned process config. The only source delta remains R04A's
single disabled gen_text_timing_rpt option; before/after hashes match
R04A exactly. No other option or HDL changed. No generic fallbacks.

A new fresh source checkout is used, leaving earlier runs intact. A
successful output still requires timing, warning and pin-map review.
No generated bitstream is approved for hardware. Compilation only.
Upload CHR-R64B-build-report.json; if failed, local-error.txt or both
Gowin logs from the new R04B run directory. No additional software needed.
