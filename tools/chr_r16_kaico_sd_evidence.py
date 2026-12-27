#!/usr/bin/env python3
"""Host-only static evidence; no hardware IO, no vendor execution or payload export.
Uses hash-gated R07/R08 static helpers. Output semantic findings, code offsets and counts,
NOT a hardware driver or a concrete mapper/flash command sequence.
"""
import argparse,json,sys
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from hashlib import sha256
def main():
    p=argparse.ArgumentParser()
    p.add_argument("archive",type=Path)
    p.add_argument("helpers",type=Path,help="directory with R07/R08 helpers and pinned Opcodes.json")
    a=p.parse_args()
    sys.path.insert(0,str(a.helpers.resolve()))
    import chr_r08_kaico_cfg as c
    from chr_r07_kaico_static import ARCHIVE_SHA,OS_SHA
    assert c.gitblob((a.helpers/"chr_r07_kaico_static.py").read_bytes())=="34561e56565d34c5cb30721948e26c228b38bdbe"
    assert c.gitblob((a.helpers/"chr_r08_kaico_cfg.py").read_bytes())=="292aad53a7954515574c2e275bad255635232e5c"
    table=(a.helpers/"Opcodes.json").read_bytes()
    assert c.gitblob(table)=="6d5e4f309252ce6fa6b0716738ffdd5a1501747d"
    d=json.loads(table)["unprefixed"]
    lens=[d[f"0x{i:02X}"]["bytes"] for i in range(256)]
    lens[0xcb]=2
    c.tests(lens)
    assert a.archive.stat().st_size==25753
    arc=a.archive.read_bytes()
    assert sha256(arc).hexdigest()==ARCHIVE_SHA
    with ZipFile(BytesIO(arc)) as z:
        info=z.getinfo("EDGB/GBOS.GB")
        assert info.file_size==32768
        b=z.read(info)
    assert sha256(b).hexdigest()==OS_SHA
    def imm(pc):return b[pc+1]|(b[pc+2]<<8)
    def expect(pc,op,addr=None):
        assert b[pc]==op,(hex(pc),hex(op))
        if addr is not None:assert imm(pc)==addr,(hex(pc),hex(addr))
    all_seen,conflict,_,_=c.walk(b,lens)
    assert len(all_seen)==19057 and not conflict
    def edge(pc,target,op=0xcd):
        assert pc in all_seen,hex(pc)
        expect(pc,op,target)
    for src,dst in [(0x021f,0x03ae),(0x021c,0x03bc),(0x0219,0x03c7),(0x0216,0x03a0),(0x022b,0x0430),(0x0240,0x05a7),(0x023d,0x0453),(0x024c,0x062b),(0x022e,0x0515)]:
        edge(src,dst,0xc3)
    for pc,addr in [(0x03b1,0xbe00),(0x03bf,0xbe00),(0x03ca,0xbe00),(0x03e6,0x0213),(0x03eb,0xbf00),(0x03f1,0xbf80),(0x0407,0xbf80),(0x0413,0xbf80),(0x03a2,0xbf00),(0x03a7,0xbf80),(0x03aa,0x0213),(0x0491,0xaaaa),(0x0534,0xaaaa),(0x0539,0xa555),(0x0552,0xa000)]:
        expect(pc,0xea,addr)
    for pc,addr in [(0x03b7,0xbe00),(0x03c2,0xbe00),(0x03f5,0xbf00),(0x041b,0xbe00)]:
        expect(pc,0xfa,addr)
    for pc,dst in [(0x03b4,0x03f5),(0x490b,0x0216),(0x493f,0x0bd2),(0x0e88,0x0fdd),(0x0e99,0x0e22),(0x0f0a,0x022b),(0x0436,0x03fd),(0x043f,0x0417),(0x044d,0x040b),(0x5324,0x0240),(0x0fc9,0x023d),(0x0470,0x0488),(0x107e,0x024c)]:
        edge(pc,dst)
    assert b[0x03f8:0x03fa]==bytes((0xe6,0x40))
    assert b[0x03fa]==0x28 and 0x03fc+int.from_bytes(b[0x03fb:0x03fc],"little",signed=True)==0x03f5
    assert b[0x03d1:0x03d3]==bytes((0xf6,2)) and b[0x03d9:0x03db]==bytes((0xe6,0xfd))
    assert b[0x03e1:0x03e3]==bytes((0xf6,1)) and b[0x0405:0x0407]==bytes((0xf6,4))
    assert b[0x49e6:0x49ee]==b"init...\0"
    expect(0x0bd4,0x21,0x0203)
    # Standard SPI command identity evidence; no mapper values/recipe output.
    for pc,cmd,callpc,dst in [
      (0x0c36,8,0x0c3a,0x0975),(0x0cf3,58,0x0cf7,0x0975),(0x0d45,55,0x0d49,0x0975),
      (0x0dde,1,0x0de2,0x0975),(0x0db7,41,0x0dbb,0x0975),(0x10ca,0,0x10ce,0x0975),
      (0x0e49,18,0x0e4d,0x0b0f),(0x1000,12,0x1004,0x0b0f),(0x103f,25,0x1043,0x0b0f)]:
        assert pc in all_seen and b[pc]==0x3e and (b[pc+1]&0x3f)==cmd and b[pc+1]&0xc0==0x40,(hex(pc),cmd)
        edge(callpc,dst)
    # 512 data bytes = zero-initialized B (wraps to 256) x two reads.
    assert b[0x0418:0x041b]==bytes((0x01,0,0))
    assert b[0x041e:0x0420]==bytes((0xfe,0xfe))
    assert b[0x043c:0x043e]==bytes((0x06,0))
    assert b[0x0442:0x0447]==bytes((0x1a,0x22,0x1a,0x22,0x05))
    assert b[0x0447]==0x20 and 0x0449+int.from_bytes(b[0x0448:0x0449],"little",signed=True)==0x0442
    # Static inspection of source of WRAM copy, not emulation.
    expect(0x05c0,0x21,0x05c6); edge(0x05c3,0x0785,0xc3)
    expect(0x0785,0x11,0xc000); expect(0x078d,0xc3,0xc000)
    assert b[0x0788:0x078d]==bytes((0x2a,0x12,0x1c,0x20,0xfb))
    expect(0x05c8,0xea,0xbf00); expect(0x05ce,0xea,0xbf80); expect(0x05d3,0xc3,0x0100)
    # Other copied stubs are flash-related, not part of read route.
    expect(0x0735,0x21,0x073a); expect(0x0782,0x21,0x0790)
    expect(0x0746,0xea,0x0aaa); expect(0x074b,0xea,0x0555); expect(0x07a2,0xea,0x0555)
    metrics={}
    for name,root in [("ordinary_buffer_read",0x0e5f),("initialization",0x0bd2),("cart_target_transfer_forbidden",0x0f1e),("write_forbidden",0x1055),("erase_forbidden",0x0515),("normal_game_handoff",0x05a7)]:
       seen,con,st,h=c.walk(b,lens,root=root)
       assert not con
       metrics[name]={"entry":f"{root:04X}","starts":len(seen),"conflicting_starts":len(con),"stops":sorted(st.items()),"direct_cartridge_store_sites":{f"{ad:04X}":n for (ad,k),n in sorted(h.items()) if k=="write"},"direct_nonwindow_stores":[[f"{pc:04X}",f"{imm(pc):04X}"] for pc in sorted(seen) if b[pc]==0xea and not 0xa000<=imm(pc)<=0xbfff]}
    assert metrics["ordinary_buffer_read"]["starts"]==416
    assert metrics["ordinary_buffer_read"]["direct_cartridge_store_sites"]=={"BE00":2,"BF00":3,"BF80":3}
    assert metrics["ordinary_buffer_read"]["direct_nonwindow_stores"]==[["03E6","0213"]]
    assert metrics["initialization"]["starts"]==940
    assert metrics["cart_target_transfer_forbidden"]["direct_cartridge_store_sites"]["AAAA"]==1
    print("R16_KAICO_SD_STATIC_PASS",json.dumps({"vendor_os_sha256":OS_SHA,"entry_rooted_starts":len(all_seen),"roots":metrics,"qualified_hardware_profile":False,"normal_game_map_access":False,"safe_passive_sd_probe":False},sort_keys=True))
if __name__=="__main__":main()
