# Draft technical questions for Gowin / ModRetro (NOT SENT)

Context: A stock ModRetro Chromatic normally boots official FPGA firmware
18.14. The board's published Gowin project uses GW5A-EV25UG256CC1/I0,
device version A. Gowin Programmer V1.9.12.04 (build 2743), using onboard
GWU2X, detected ID 0x0001281B and completed Read Device Codes with UserCode
0x1337D00D and Status Code 0x70026020. No programming was requested.
The CLI requested 2.5 MHz but printed GWU2X @1.33 MHz. We wish to validate
only a temporary configuration into SRAM, using the original official stock
bitstream as a rehearsal, without changing flash or OTP.

1. For GW5A-25, is status bit 5 memory_erase active-high for the completed
   SRAM erase, a latched initialization indicator, or another condition?
   Is the above status normal for a running stock image?
2. UG714-1.0.6E sections 3.4.1/3.4.2 require >=15 MHz for device version A.
   Does the reported GWU2X scan frequency also represent the SRAM transfer
   clock, or does Programmer change it automatically during operation?
3. Is there a manufacturer-supported way to qualify the effective SRAM
   configuration clock with the onboard GWU2X, without loading a bitstream or
   altering flash? Does the documented minimum apply to this board and
   selected device version? Is actual silicon revision distinguishable by a
   nondestructive read using the supported programmer?
4. For the exact board and Programmer version, what status/UserCode and
   completion evidence are expected after successful SRAM-only programming,
   and what recovery steps are manufacturer-supported if this is interrupted?
5. Are any particular power/cartridge-slot conditions or board revisions
   relevant to safe SRAM-only testing with native official firmware?

No raw personal logs, paths, cable serial numbers, custom bitstreams or
other owner data required for these technical questions. No contact sent.
