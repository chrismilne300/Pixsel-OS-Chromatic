"""CHR-R49 pure address/control model from pinned official FPGA source.
No source or device downloads/opening. Not a Verilog simulation or hardware data.
Usage: python transport_source_model.py /path/to/source-root
"""
from pathlib import Path
from hashlib import sha1
import json,sys

PINS={
    'esp32t/src/rtl/EMU/CORE/gb.v':'61144f4c58fa9d0fb19768df2c07521cad2612c6',
    'esp32t/src/rtl/EMU/cart.v':'9bfa448fa3349483c3221de879b302542c9b9638',
    'esp32t/src/rtl/EMU/cartridge_interface.v':'3c57ff59b16706f2a5bf4474582ebc7b3d554170',
    'esp32t/src/rtl/EMU/emu_system_top.v':'b3fee7b3846925cdda9ce206aa99cbfdd52f45f2',
    'esp32t/src/top.v':'fa60189ec47c85caad67815f07bdb326cfab59cf',
}
# gb.v 178-183, 189, 1148-1169. CPU-only; no DMA, boot ROM disabled by default.
def cpu_bus(a, *, boot=False):
    rom=not bool(a&0x8000)
    cram=(a>>13)==0b101
    wram=(a>>14)==0b11 and ((a>>9)&31)!=31
    ncs=not(cram or wram)
    a15=bool(a&0x8000) or boot
    selected=not a15 or (not ncs and not bool(a&0x4000))
    return dict(A=(a&0x7fff)|(int(a15)<<15),nCS=int(ncs),cart_sel=selected,
                rom=rom,cram=cram,wram=wram)

def verify(path):
    root=Path(path)
    for relative,expected in PINS.items():
        p=root/relative
        if not p.is_file(): p=root/Path(relative).name # optional local mirror
        raw=p.read_bytes()
        actual=sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        assert actual==expected,(str(p),actual,expected)

def release_ticks():
    # top.v 232-246. State after asynchronous falling edge followed by release.
    counter=0; done=0; sync=0
    for tick in range(1,64):
        sync_next=((sync&1)<<1)|done
        if counter<15: counter+=1
        else: done=1
        sync=sync_next
        if sync>>1: return tick
    raise AssertionError("Never released")

def main():
    verify(sys.argv[1]); categories={}
    for a in range(65536):
        b=cpu_bus(a)
        # Independent expected address ranges; WRAM /CS true does not imply cart selection.
        assert b["cart_sel"] == (a<0x8000 or 0xa000<=a<0xc000),hex(a)
        assert b["nCS"] == int(not (0xa000<=a<0xfe00)),hex(a)
        category=(b['nCS'],b['cart_sel'])
        categories[category]=categories.get(category,0)+1
    assert release_ticks()==18
    cases={f'{a:04X}':cpu_bus(a) for a in [0x0213,0x1283,0x4b79,0x8000,0x9fff,0xa000,0xbe00,0xbf00,0xbf80,0xbfff,0xc000,0xfdff,0xfe00,0xff01]}
    assert cases["0213"]["cart_sel"] and cases["0213"]["nCS"]==1
    for addr in ("BE00","BF00","BF80"):
        assert cases[addr]["cart_sel"] and cases[addr]["nCS"]==0
    for addr in ("C000","FDFF"):
        assert not cases[addr]["cart_sel"] and cases[addr]["nCS"]==0
    assert cpu_bus(0x0213,boot=True)["A"] == 0x8213 and not cpu_bus(0x0213,boot=True)["cart_sel"]
    print(json.dumps(dict(source_blobs_verified=PINS,cpu_addresses_tested=65536,
       category_counts={f'nCS={k[0]},cart_sel={k[1]}':v for k,v in categories.items()},
       representative_cases=cases,reset_release_xclk_cycles=release_ticks(),
       model_only=True,physical_io=False),indent=2))
if __name__=="__main__": main()
