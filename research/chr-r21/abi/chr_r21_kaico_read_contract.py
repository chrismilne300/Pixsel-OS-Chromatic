#!/usr/bin/env python3
"""Static ABI audit of owner supplied archive; no execution, binary output or I/O."""
import argparse,json,sys
from collections import deque
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser()
p.add_argument("archive",type=Path)
p.add_argument("helpers",type=Path)
args=p.parse_args()
sys.path.insert(0,str(args.helpers.resolve()))
import chr_r08_kaico_cfg as c
from chr_r07_kaico_static import ARCHIVE_SHA,OS_SHA
pins={"chr_r07_kaico_static.py":"34561e56565d34c5cb30721948e26c228b38bdbe",
      "chr_r08_kaico_cfg.py":"292aad53a7954515574c2e275bad255635232e5c",
      "Opcodes.json":"6d5e4f309252ce6fa6b0716738ffdd5a1501747d"}
for path,digest in pins.items():
    assert c.gitblob((args.helpers/path).read_bytes())==digest,path
data=args.archive.read_bytes()
assert len(data)==25753 and sha256(data).hexdigest()==ARCHIVE_SHA
with ZipFile(BytesIO(data)) as z:b=z.read("EDGB/GBOS.GB")
assert len(b)==32768 and sha256(b).hexdigest()==OS_SHA
table=json.loads((args.helpers/"Opcodes.json").read_text())
lens=[table["unprefixed"][f"0x{i:02X}"]["bytes"] for i in range(256)]
lens[0xcb]=2
c.tests(lens)
seen,conflicts,_,_=c.walk(b,lens)
assert len(seen)==19057 and not conflicts
def expect(pc,op,imm=None):
    assert pc in seen and b[pc]==op,(hex(pc),hex(op))
    if imm is not None:
        assert int.from_bytes(b[pc+1:pc+lens[op]],"little")==imm,hex(pc)
def signed(x):return x if x<128 else x-256
def addr(pc):return int.from_bytes(b[pc+1:pc+3],"little")
def hx(x):return f"{x:04X}"
# Local stack CFG: calls assumed balanced ONLY in nominal analysis.
# Relative SP is zero at routine entry; a balanced RET exits at +2.
def local(root,end):
    q=deque([(root,0)]);states=set();returns=set();refs=set();calls=set()
    while q:
        pc,sp=q.popleft()
        if (pc,sp) in states:continue
        assert root<=pc<end and pc in seen,(hex(root),hex(pc))
        assert -64<=sp<=32,(hex(pc),sp)
        states.add((pc,sp))
        op=b[pc];n=lens[op];nxt=pc+n
        if op==0xf8:refs.add((pc,sp+signed(b[pc+1])))
        if op in (0xc5,0xd5,0xe5,0xf5):sp-=2
        if op in (0xc1,0xd1,0xe1,0xf1):sp+=2
        if op==0x33:sp+=1
        if op==0x3b:sp-=1
        if op==0xe8:sp+=signed(b[pc+1])
        if op in (0x31,0xf9,0xe9,0xd9,0x10,0x76):raise AssertionError(hex(pc))
        if op in (0xc9,*c.RETC):
            returns.add((pc,sp+2))
            if op==0xc9:continue
        if op in c.CALL:calls.add((pc,addr(pc),sp-2))
        elif op in c.JP:
            q.append((addr(pc),sp))
            if op==0xc3:continue
        elif op in c.JR:
            q.append((nxt+signed(b[pc+1]),sp))
            if op==0x18:continue
        elif op in c.RST:calls.add((pc,op&0x38,sp-2))
        q.append((nxt,sp))
    return {"states":len(states),"local_sp_min":min(s for _,s in states),
            "local_sp_max":max(s for _,s in states),
            "return_pc_and_sp_after_ret":[[hx(pc),sp] for pc,sp in sorted(returns)],
            "argument_stack_reference_offsets":[[hx(pc),off] for pc,off in sorted(refs) if off>=2],
            "direct_calls_with_entry_sp":[[hx(pc),hx(t),sp] for pc,t,sp in sorted(calls)]}
blocks={"command_stream":(0xb0f,0xbd2),"start_stream":(0xe22,0xe5f),"ordinary_buffer":(0xe5f,0xf1e),
        "token_wait":(0x417,0x430),"buffer_transfer":(0x430,0x453),
        "stream_stop":(0xfdd,0x1018),"cache_literal":(0x131d,0x1373),
        "cache_relative":(0x1373,0x1408)}
stats={name:local(*rng) for name,rng in blocks.items()}
assert stats["token_wait"]["return_pc_and_sp_after_ret"]==[["042F",2],["042F",4]]
for name in blocks.keys()-{"token_wait"}:
    assert {r[1] for r in stats[name]["return_pc_and_sp_after_ret"]}=={2},name
# Token timeout: success skips first pop, timeout falls into double pop.
for pc,op,imm in [(0x417,0xc5,None),(0x418,0x01,0),(0x422,0x0d,None),
 (0x425,0x05,None),(0x428,0xcd,0x040b),(0x42b,0xc1,None),
 (0x42c,0x1e,None),(0x42e,0xc1,None),(0x42f,0xc9,None),
 (0x43f,0xcd,0x417),(0x442,0x1a,None),(0x450,0x1e,0),(0x452,0xc9,None)]:
    expect(pc,op,imm)
assert b[0x420]==0x28 and 0x422+signed(b[0x421])==0x42e
assert b[0x423]==0x20 and 0x425+signed(b[0x424])==0x41b
assert b[0x426]==0x20 and 0x428+signed(b[0x427])==0x41b
def iterations(token_after=None):
    B=C=n=0
    while True:
        n+=1
        if n==token_after:return n,"success"
        C=(C-1)&255
        if C:continue
        B=(B-1)&255
        if not B:return n,"timeout"
assert iterations()==(65536,"timeout")
assert iterations(65536)==(65536,"success")
assert iterations(1)==(1,"success")
# Startup path establishes controller and SD state prior to ordinary reads.
expect(0x490b,0xcd,0x0216);expect(0x493f,0xcd,0x0bd2)
expect(0x0bd4,0x21,0x0203);expect(0x0e22,0x21,0x0203);expect(0x0e26,0x0f)
expect(0x0e2b,0x3e,9);expect(0x0e3a,0x3d);expect(0x0e3b,0x20)
expect(0x0e66,0x21,0xc001);expect(0x0e81,0x21,0xc004)
expect(0x03aa,0xea,0x0213)
# Busy-poll loop and stop-result discard.
expect(0x3f5,0xfa);expect(0x3f8,0xe6);expect(0x3fa,0x28)
assert 0x3fc+signed(b[0x3fb])==0x3f5
expect(0x1004,0xcd,0xb0f);expect(0x1007,0xe8,5)
expect(0x1009,0x21);expect(0x1017,0xc9)
assert all(b[pc]==0x36 for pc in (0x100c,0x100f,0x1012,0x1015))
# Cache equal-key returns success; miss commits tag before lower call.
for pc,op,imm in [(0x1341,0x5f,None),(0x1342,0xc9,None),
 (0x1347,0x21,0xc012),(0x134b,0x22,None),(0x134e,0x22,None),
 (0x1351,0x22,None),(0x1354,0x77,None),(0x136d,0xcd,0xe5f),
 (0x1370,0xe8,8),(0x1372,0xc9,None),(0x1399,0x5f,None),
 (0x139a,0xc3,0x1405),(0x13a1,0x21,0xc016),(0x13a5,0x22,None),
 (0x13a8,0x22,None),(0x13ab,0x22,None),(0x13ae,0x77,None),
 (0x1400,0xcd,0xe5f),(0x1403,0xe8,8),(0x1405,0xe8,4),(0x1407,0xc9,None)]:
    expect(pc,op,imm)
# Count lower byte controls loop; stream cursor advances full 16-bit count.
for pc,op,imm in [(0x430,0xd1,None),(0x431,0xe1,None),(0x432,0xc1,None),
 (0x43c,0x06,0),(0x446,0x05,None),(0x447,0x20,None),(0x44a,0x0d,None),
 (0x44b,0x20,None),(0x0edd,0x86,None),(0x0ee1,0x8e,None),
 (0x0ef3,0x8e,None),(0x0ef7,0x8e,None)]:
    expect(pc,op,imm)
assert 0x449+signed(b[0x448])==0x442 and 0x44d+signed(b[0x44c])==0x43e
for pc,off in [(0xe63,6),(0xe6c,7),(0xe75,8),(0xe7e,9),(0xec2,12),(0xec8,13)]:
    expect(pc,0xf8,off)
count_examples={str(n):{"stream_cursor_advance":n,"nominal_sector_iterations":(n&255) or 256}
                for n in (0,1,8,255,256,257,512,65535)}
assert count_examples["0"]["nominal_sector_iterations"]==256
assert count_examples["257"]["nominal_sector_iterations"]==1
for pc,op in [(0x442,0x1a),(0x443,0x22),(0x444,0x1a),(0x445,0x22),(0x449,0x1a)]:
    expect(pc,op)
expect(0x44d,0xcd,0x040b)
def direct_call_sites(target):
    return [hx(pc) for pc in sorted(seen) if b[pc] in c.CALL and addr(pc)==target]
assert direct_call_sites(0xe5f)==["136D","1400","2082"]
assert direct_call_sites(0x417)==["043F","046D"]
footprints={}
for name,r in [("ordinary_buffer",0xe5f),("cache_literal",0x131d),
               ("cache_relative",0x1373),("stop_stream",0xfdd)]:
    sc,cf,_,_=c.walk(b,lens,root=r)
    assert not cf
    byteset={pc+i for pc,n in sc.items() for i in range(n)}
    overwritten={p for p in byteset if 0x216<=p<0x8000}
    footprints[name]={"instruction_starts":len(sc),"unique_instruction_bytes":len(byteset),
                      "within_overwrite_bytes":len(overwritten),
                      "retained_prefix_instruction_bytes":len(byteset-overwritten)}
assert footprints["ordinary_buffer"]=={"instruction_starts":416,"unique_instruction_bytes":655,
        "within_overwrite_bytes":655,"retained_prefix_instruction_bytes":0}
out={"archive_sha256":ARCHIVE_SHA,"vendor_os_sha256":OS_SHA,
     "entry_rooted_instruction_starts":len(seen),"conflicts":len(conflicts),
     "static_local_stack":stats,
     "ordinary_buffer_direct_call_sites":direct_call_sites(0xe5f),
     "token_helper_direct_call_sites":direct_call_sites(0x417),
     "token_wait_counter_iterations":65536,"token_timeout_corrupts_return_stack":True,
     "buffer_no_status_branch_after_token_helper":True,
     "busy_poll_software_deadline":False,"stop_status_propagated":False,
     "cache_equal_key_bypasses_read":True,"cache_tag_committed_before_read":True,
     "count_width_comparison":count_examples,"instruction_footprints":footprints,
     "stock_startup_state_required":True,"hardware_sd_mode_verified":False,
     "physical_mapping_proven":False,"safe_call_adapter_qualified":False,"device_actions":0}
print(json.dumps(out,indent=2,sort_keys=True))
