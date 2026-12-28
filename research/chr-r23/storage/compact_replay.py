#!/usr/bin/env python3
"""Compact helper experiment, only in pinned R22 SameBoy callback fixture.
No full image created or written, no hardware operations. Candidate addresses
are *not* qualified as deployable caves; count-fit experiment only.
Usage: python compact_replay.py OWNER.zip libsameboy.so R22_TIMEOUT_DIR
"""
from pathlib import Path
import sys,hashlib
prior=Path(sys.argv.pop(3)).resolve()
sys.path.insert(0,str(prior))
import r22_repair_replay as r
source=(prior/'r22_repair_replay.py').read_text()
# Use exact original code slices and original tests; no device interactions.
pins={
 'r22_repair_replay.py': 'a741dd9311c7b716185da7f07d51178b31971a12f69197ee398e028123f51227',
 'token_helper_replay.py': '8a90cde2e0a7b21da3b103f7b5c8fb5427bb5629e986f7cc62127cf76d546879'
}
for name,digest in pins.items():
 assert hashlib.sha256((prior/name).read_bytes()).hexdigest()==digest,name
def H(s):return bytes.fromhex(s)
def patch():
 d={}
 def old(a,z):d.update((i,r.rom[i]) for i in range(a,z))
 def put(a,b):d.update((a+i,v) for i,v in enumerate(b))
 def branch(a,b,opcode):put(a,bytes([opcode,b&255,b>>8]))
 for lo,hi in [(0x213,0x214),(0x3ae,0x3bc),(0x3f5,0x430),(0x430,0x453),(0xfdd,0x101b)]:
  old(lo,hi)
 # Confirm exact baseline before redirect.
 assert r.rom[0x42b]==0xc1 and r.rom[0x436:0x439]==H("CD FD 03")
 assert r.rom[0x43f:0x442]==H("CD 17 04")
 assert r.rom[0x3b7:0x3bc]==H("FA 00 BE 5F C9")
 assert r.rom[0x3f5:0x3fd]==H("FA 00 BF E6 40 28 F9 C9")
 put(0x42b,H("37"))
 # Guard: valid -> existing mode-enable routine with untouched HL/BC;
 # invalid -> unwind helper frame, not caller frame; E=D3/carry set.
 guard=H("78 B7 20 05 79 B7 C2 FD 03 F1 1E D3 37 C9")
 # Token: failure returns to ultimate caller, not copy loop; preserve E.
 token=H("CD 17 04 D0 F1 37 C9")
 # Ready: identical R22 code, bounded polling preserving BC.
 ready=H("C5 01 00 00 FA 00 BF E6 40 20 09 0D 20 F6 05 20 F3 C1 37 C9 C1 C9")
 # TX lands here after ready call; return failure without touching RX.
 tail=H("1E D3 D8 FA 00 BE 5F C9")
 stop=H("1E 00 CD DD 0F 7B B7 C8 37 C9")
 regions={"guard":(0x0270,guard),"token":(0x7ca1,token)}
 for name,blob in (("ready",ready),("tail",tail),("stop",stop)):
  a,b=list(regions.values())[-1]
  regions[name]=(a+len(b),blob)
 for name,(addr,blob) in regions.items():
  assert all(x==0xff for x in r.rom[addr:addr+len(blob)]),name
  put(addr,blob)
 branch(0x436,regions["guard"][0],0xcd)
 branch(0x43f,regions["token"][0],0xcd)
 branch(0x3f5,regions["ready"][0],0xc3)
 branch(0x3b7,regions["tail"][0],0xc3)
 # Keep stop wrapper address as a label only for replay. Caller integration is
 # not qualified. CRC remains separate: reserve 48 bytes (not placed here).
 crc_start=regions["stop"][0]+len(stop)
 assert crc_start+48<=0x7d00
 assert len(guard)<=16 and crc_start-0x7ca1+48<=95
 return d,regions,crc_start
r.code,regions,crc_start=patch()
print("OOL sizes:",{k:len(v[1]) for k,v in regions.items()},"CRC reservation=48; combined=",sum(len(v[1]) for v in regions.values())+48,file=sys.stderr)
# Replay the original tests with only the fixture stop entry relocated.
tests=source.split("if __name__=='__main__':",1)[1]
assert tests.count("0x70a0")==1
tests=tests.replace("0x70a0",hex(regions["stop"][0]))
# Receipt enriched by caller after original test runner; all 21 asserts remain.
exec(compile("if True:"+tests,"pinned_r22_tests","exec"),r.__dict__)
