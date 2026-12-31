# Updated technical clarification request (draft only; NOT SENT)

Stock late-model Chromatic, official stock FPGA version 18.14, onboard
GWU2X, compiled project targets GW5A-25A, detected shared ID 0x0001281B.
Stock-only read command returned UserCode 0x1337D00D and raw status
0x70026020, and reported 1.33 MHz. No configuration transfer attempted.
SUG502-2.3E section 4.6 explains that U2X CLI frequency is fixed at
1.33 MHz; UG714 revision-A configuration guidance sets a 15 MHz lower
bound; UG1003 describes bridge JTAG tests up to 15 MHz.

Please clarify:

1. Which hardware revision is actually used, and how can the die revision
   be established nondestructively using a supported procedure?
2. Does UG714's stated revision-A clock minimum apply to the Chromatic's
   exact onboard configuration path? If so, what manufacturer-supported
   SRAM-only tool/mode establishes the required actual TCK on GWU2X?
3. Is 0x70026020 a normal running-stock status, including bit 5, and what
   observed completion/status is required to establish a successful
   volatile stock write?
4. Which supported procedure recovers an interrupted SRAM-only transfer
   or different temporary configuration without altering persistent flash?
   Is a normal power cycle sufficient under the applicable board and power
   conditions, and what verification is required before testing?

Do not send raw personal logs, identifiers, custom firmware, or private
paths. No third-party contact undertaken.
