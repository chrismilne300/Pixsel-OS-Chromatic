# CHR-R80A — actual vendor scan compatibility correction

Owner R80 ZIP passed integrity check. Exact official stock file hash verified; normal 18.14 baseline; Gowin CLI exited zero, no stderr, actual GWU2X cable /0/None/null and 1.33 MHz, ID 0x0001281B and one FPGA. Scan lists a family of possible model variants; previous board/source target is GW5A-25A; the next operation must select and report that exact target. R80 held on strict 2.5MHz output grammar before any code read or SRAM load; no attempt reserved. This is a parser mismatch, not a hardware fault.

Gowin SUG502E section 3.1 Figure 3-3 documents GWU2X default 1.33 MHz. Preserve the CLI request (2.5MHz), which this actual GWU2X reports at its default clock. R80A matches only the observed cable endpoint and 1.33 MHz, normalizes separator whitespace, and checks the same canonical cable across all stages. Reject changed endpoint, frequencies, ambiguous duplicates and wrong targets. CLI code read syntax is corroborated by SUG502E Figure 4-16 (GW5A-25A). Actual code/status and program output remain unobserved; all other gates, status mask, stock image hash, original R80 one-shot lock, and no automatic retry retained. No driver or firmware change to resolve this mismatch. A fresh cable/target scan after reconnect remains necessary for this session but is automated.

R80A does not qualify custom firmware, recovery from custom SRAM, complete electrical behavior or persistent flash equality. All custom device stages remain blocked. The owner result is private; the repository contains derived findings and a representative scan-format fixture only.

Refs:
- https://cdn.gowinsemi.com.cn/SUG502E.pdf (sections 3.1, 4.5, 4.7 and Figure 4-16)
- https://cdn.gowinsemi.com.cn/TN711E.pdf (Table 6; no status guard relaxed)
