# CHR-R64B — Windows PowerShell case-distinct JSON regression

Owner R04A report 31 Dec 2026: exact compiler SHA256 unchanged, 89/89 source
pins verified, MiSTer HEAD matches, stage compatibility_delta BLOCKED,
compilation_attempted false, zero artifact or device calls. local-error:
Windows PowerShell ConvertFrom-Json rejected case-distinct Show_All_Warnings
and show_all_warnings in official process config.

R04B verifies the exact original process config SHA256, then uses a
case-sensitive raw-text check of the one explicitly false timing-report
key. No JSON conversion, no config change. The exact original and resulting
Tcl hashes are still identical to R04A, so the delta remains one disabled
reporting option only. No other options/source modified. Do not deploy.

Fixtures are exact build_options.tcl and evt1_x2_process_config.json from
public ModRetro/oss-chromatic-console-fpga stock commit
a01aa375147943cbcd4a41f41585220d55e0c28a, used only to run the real
compatibility function offline in Windows CI, not bundled with owner ZIP.
Fixture bytes match pinned Git object IDs and SHA256s. Five synthetic
JSON regression cases plus one actual pinned-file end-to-end dry test,
in addition to prior 70 synthetic checks. CI pending at publication.
Actual R04B compiler and hardware not run yet.
