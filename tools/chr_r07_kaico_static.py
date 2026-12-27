#!/usr/bin/env python3
"""Data-only candidate register signatures in the exact R06 vendor OS.
Never execute, emulate, load, modify or export the OS. The raw byte scan is
deliberately NOT a disassembly: matches can be operands, text, graphics, data.
No candidate register is safe-qualified by this program.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
from io import BytesIO
from zipfile import ZipFile
ARCHIVE_SHA="c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455"
OS_SHA="a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae"
X_REGS=(0xBD00,0xBD01,0xBD0A)
def scan(b):
    # SM83 LD A,(a16), LD (a16),A, LD HL,a16, LD BC,a16, LD DE,a16.
    # All offsets scanned, no inference of reachable code or register role.
    op={0xFA:"absolute_read_shape",0xEA:"absolute_write_shape",0x21:"hl_load_shape",0x01:"bc_load_shape",0x11:"de_load_shape"}
    c=Counter()
    for i in range(len(b)-2):
        if b[i] in op:
            address=b[i+1]|(b[i+2]<<8)
            if 0xA000<=address<=0xBFFF:c[address,op[b[i]]]+=1
    return c
def main():
    synthetic=bytes([0xFA,0,0xBD,0xEA,0,0xBD,0x21,1,0xBD,0x01,10,0xBD])
    c=scan(synthetic)
    assert c[0xBD00,"absolute_read_shape"]==1 and c[0xBD00,"absolute_write_shape"]==1
    assert c[0xBD01,"hl_load_shape"]==1 and c[0xBD0A,"bc_load_shape"]==1
    assert not scan(b"\xFA\x00")
    # Reuse the hash-inventoried R06 vendor fetch (same URI, bounds and redirect policy).
    prior=runpy.run_path(str(Path(__file__).with_name("chr_r06_kaico_inventory.py")))
    data=prior["data"]
    assert len(data)==25753 and sha256(data).hexdigest()==ARCHIVE_SHA
    with ZipFile(BytesIO(data)) as z:
        info=z.getinfo("EDGB/GBOS.GB")
        assert info.file_size==32768
        with z.open(info) as f:b=f.read(32769)
    assert len(b)==32768 and sha256(b).hexdigest()==OS_SHA
    print("R07_KAICO_HASH_GATE_PASS",OS_SHA)
    print("R07_KAICO_HEADER_METADATA cgb=%02x cart_type=%02x rom_size=%02x ram_size=%02x header_checksum_valid=%s"%
       (b[0x143],b[0x147],b[0x148],b[0x149],(sum(-v-1 for v in b[0x134:0x14D])&255)==b[0x14D]))
    c=scan(b);types=("absolute_read_shape","absolute_write_shape","hl_load_shape","bc_load_shape","de_load_shape")
    for a in X_REGS:
        print(f"R07_KAICO_X_REFERENCE {a:04X} "+" ".join(f"{t}={c[a,t]}" for t in types))
    # Addresses with BOTH absolute read and write patterns. Aggregate by address only.
    dual=[a for a in range(0xA000,0xC000) if c[a,types[0]] and c[a,types[1]]]
    for a in dual:
        print(f"R07_KAICO_DUAL_SIGNATURE {a:04X} read_shape={c[a,types[0]]} write_shape={c[a,types[1]]}")
    print("R07_KAICO_STATIC_PASS_NO_COMPATIBILITY dual_shapes=",len(dual),"total_scan_shapes=",sum(c.values()))
if __name__=="__main__":main()
