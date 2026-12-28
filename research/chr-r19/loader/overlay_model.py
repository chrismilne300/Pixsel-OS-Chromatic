#!/usr/bin/env python3
"""R19 synthetic overlay layout contract. Host simulation ONLY, not a GBOS builder.
Uses non-executable deterministic patterns; no vendor file, device IO or binary output.
Layout and stated entry model the R19 static observations; the validation gates
are new conservative requirements, not assertions about original loader checks.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
SIZE=0x8000; BANK=0x1000; COUNT=8; START=0x216; MARKER=0x201; ENTRY=0x8e5
SYNTHETIC_MAGIC=b"R19 NONEXECUTABLE SYNTHETIC FIXTURE"
class Reject(ValueError):pass
@dataclass(frozen=True)
class Manifest:
    scope:str
    image_size:int
    start:int
    entry:int
    digest:str
def fixture(seed):
    # Deterministic synthetic pattern, intentionally invalid retail ROM header.
    data=bytearray((i*29+seed+i//256) % 256 for i in range(SIZE))
    data[:len(SYNTHETIC_MAGIC)]=SYNTHETIC_MAGIC
    data[0x100:0x150]=b"X"*0x50
    return bytes(data)
def stage_banks(data):
    return tuple(data[i:i+BANK] for i in range(0,len(data),BANK))
def simulate(stock,banks,manifest):
    """Return only in-memory synthetic new image + report; never write a file."""
    if manifest.scope!="SYNTHETIC_ONLY":raise Reject("scope")
    if manifest.image_size!=SIZE or len(stock)!=SIZE:raise Reject("image size")
    if manifest.start!=START:raise Reject("boot prefix boundary")
    if manifest.entry!=ENTRY:raise Reject("entry mismatch")
    if not stock.startswith(SYNTHETIC_MAGIC) or stock[0x100:0x150]!=b"X"*0x50:raise Reject("stock fixture")
    if len(banks)!=COUNT or any(not isinstance(b,bytes) or len(b)!=BANK for b in banks):raise Reject("incomplete bank staging")
    staged=b"".join(banks)
    if not staged.startswith(SYNTHETIC_MAGIC) or staged[0x100:0x150]!=b"X"*0x50:raise Reject("staged fixture")
    if sha256(staged).hexdigest()!=manifest.digest:raise Reject("digest mismatch")
    # Commit only after all validation; return immutable bytes. No hardware mode.
    out=bytearray(stock);out[START:SIZE]=staged[START:SIZE];out[MARKER]=1
    return bytes(out),dict(staged_bytes=len(staged),staged_banks=len(banks),overlay_bytes=SIZE-START,retained_prefix_bytes=START,explicit_marker_offset=MARKER,reentry_offset=ENTRY,entry_from_staged=out[ENTRY]==staged[ENTRY])
def run_tests():
    stock=fixture(7);data=fixture(91);banks=stage_banks(data);proof=Manifest("SYNTHETIC_ONLY",SIZE,START,ENTRY,sha256(data).hexdigest())
    assert stock[ENTRY]!=data[ENTRY]
    out,report=simulate(stock,banks,proof)
    assert out[:MARKER]==stock[:MARKER] and out[MARKER]==1 and out[MARKER+1:START]==stock[MARKER+1:START]
    assert out[START:]==data[START:]
    assert out[ENTRY]==data[ENTRY] and out[0x100:0x150]==b"X"*0x50
    assert out[START-1]==stock[START-1] and out[START]==data[START] and out[-1]==data[-1]
    tested={"layout_and_marker":True,"entry_08E5_not_0100":True,"copy_boundaries":True}
    bad=[]
    for name,source,bs,m in [
      ("scope",stock,banks,replace(proof,scope="PHYSICAL")),
      ("size",stock,banks,replace(proof,image_size=SIZE-1)),
      ("stock_short",stock[:-1],banks,proof),
      ("prefix",stock,banks,replace(proof,start=0x215)),
      ("entry",stock,banks,replace(proof,entry=0x100)),
      ("wrong_stock_type",bytes(SIZE),banks,proof),
      ("missing_bank",stock,banks[:-1],proof),
      ("extra_bank",stock,banks+(banks[0],),proof),
      ("short_bank",stock,banks[:-1]+(banks[-1][:-1],),proof),
      ("stage_wrong_type",stock,(bytes(BANK),)+banks[1:],proof),
      ("altered_sector",stock,banks[:-1]+(bytes([banks[-1][0]^1])+banks[-1][1:],),proof),
      ("bank_order",stock,banks[:1]+(banks[2],banks[1])+banks[3:],proof),
      ("wrong_hash",stock,banks,replace(proof,digest="0"*64)),
    ]:
        before=sha256(source).hexdigest()
        try:simulate(source,bs,m)
        except Reject as exc:bad.append({"case":name,"rejected":str(exc),"input_unchanged":sha256(source).hexdigest()==before})
        else:raise AssertionError(name+" unexpectedly accepted")
    assert all(x["input_unchanged"] for x in bad)
    return dict(scope="HOST_SYNTHETIC_ONLY",pass_cases=tested,rejections=bad,layout=report,physical_semantics_qualified=False,device_actions=0,vendor_payload_bytes=0,rom_files_written=0)
if __name__=="__main__":print(json.dumps(run_tests(),indent=2,sort_keys=True))
