# CHR-R80A hardware result — pause hardware tests

Owner returned a valid evidence archive. Exact GWU2X endpoint, target GW5A-25A
(0x0001281B) and expected stock UserCode 0x1337D00D now independently observed
by the installed vendor CLI. Both scan and code-read exited zero, stderr empty.
Owner reported normal stock 18.14 boot before connecting. No SRAM load, flash
operation, or one-shot reservation; no post-boot test was executed. Raw status
0x70026020 sets bits 5,13,14,17,28,29,30. Required DONE/security/init/wakeup
mask passes; existing conservative blocked mask matches only bit 5.

GW5A-25 TN711E Table 6 labels bit 5 memory_erase without defining polarity or
timing. It separately defines bit 31 as bulk erase in progress, clear here.
The exact pinned openFPGALoader v1.2.0 source (gowin.cpp SHA256
bc4918dba231310d7ba18e4a75c4e4d64a7ac622b4d919370dc6e6d8ab477421,
eraseSRAM implementation) treats bit 5 high as completion of SRAM erase, not
an ongoing erase. This supports an interpretation of the stock baseline as
normal, not as an erase operation during these read-only calls. It is third-party
implementation evidence and does not conclusively establish the meaning for
this board/CLI. Do not change the guard merely to pass an observed value;
obtain vendor clarification or independently verified exact-device evidence.
The owner's concern about repeated stops is acknowledged: pause hardware tests,
no retries or new programming package at this checkpoint. All existing
firmware gates remain intact and no custom firmware is authorized.
No raw owner logs included.

References:
- https://cdn.gowinsemi.com.cn/TN711E.pdf (Table 6, GW5A-25)
- https://github.com/trabucayre/openFPGALoader/blob/v1.2.0/src/gowin.cpp (existing pinned source).
