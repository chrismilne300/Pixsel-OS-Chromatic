#!/usr/bin/env python3
"""Source-gated exact MCU packet-parser subset for disposable HOST test only."""
from hashlib import sha1
from pathlib import Path
import sys
src,out=map(Path,sys.argv[1:])
gates={
 "fpga_rx.c":"429026fc2dd709b00ade2a3d61128fe4709b753a",
 "fpga_common.h":"825f6d74c4f444fc98a8226941b8f0788e625a1b",
 "crc8_sae_j1850.c":"370c565e3211c5d3632d2e4ab2140399cbb8d0f4",
 "crc8_sae_j1850.h":"2cad40b42a9363d34f436b9f09d852813707e4a3"}
for n,h in gates.items():
    b=(src/n).read_bytes()
    assert sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==h,n
rx=(src/"fpga_rx.c").read_text()
common=(src/"fpga_common.h").read_text()
def cut(s,a,b):
    assert s.count(a)==1 and s.count(b)==1,(a,b)
    return s[s.index(a):s.index(b,s.index(a))]
parts=[
    cut(common,"typedef enum {","TaskHandle_t* FPGA_GetTxTaskHandle"),
    cut(rx,"typedef enum {\n    kScanForHeaderMarker","static uint8_t RxBuffer"),
    "static inline bool IsHeaderMarker(const uint8_t NextByte);\n",
    cut(rx,"static bool ReconstructMsg(uint8_t *pBuffer, RxMsg_t *pMsg)\n{","static void ProcessMessage(const RxMsg_t *const pMsg)\n{"),
    rx[rx.index("static inline bool IsHeaderMarker(const uint8_t NextByte)\n{"):],
]
out.write_text("/* Generated exact-source function subset. HOST ONLY. */\n"+"\n".join(parts))
print("R09_MCU_WIRE_SOURCE_GATE_PASS exact_four_blobs")
