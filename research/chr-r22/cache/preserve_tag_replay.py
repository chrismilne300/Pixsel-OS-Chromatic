#!/usr/bin/env python3
"""R22 cache eligibility repair: strictly scoped in-memory emulator replay.
Only the archive-owned wrappers execute; scripted lower read and synthetic WRAM.
No output ROM, no hardware interface, no proprietary bytes emitted.
"""
from pathlib import Path
import argparse,hashlib,json,sys

p=argparse.ArgumentParser()
p.add_argument("archive",type=Path)
p.add_argument("sameboy",type=Path)
p.add_argument("prior_setup",type=Path,help="Exact R21 vendor-replay/token_helper_replay.py")
args=p.parse_args()
src=args.prior_setup.read_bytes()
blob=hashlib.sha1(f"blob {len(src)}\0".encode()+src).hexdigest()
assert blob=="c7c51e983046a72b1231b6502f208dfbeb1e1566",blob
libsha=hashlib.sha256(args.sameboy.read_bytes()).hexdigest()
assert libsha=="314df98c0998d49aed444e0f23157c42b26314e2603ad193459c23d7b0008e7c"
# Reuse the unchanged R21 emulator setup and its exact archive hash guards.
# The independently recovered SameBoy library has a different verified build hash.
old="0f27d42e5294022736b95fd3818f70bbac314245fe008e5fa879f866739785b6"
assert src.count(old.encode())==1
sys.argv=["r21_setup",str(args.archive.resolve()),str(args.sameboy.resolve())]
ctx={"__name__":"r21_setup"}
exec(compile(src.replace(old.encode(),libsha.encode()),"pinned-r21", "exec"),ctx)
globals().update({k:v for k,v in ctx.items() if not k.startswith("__") and k not in {"args","p","sys"}})
# 2 x two-byte JR; retain literal/relative wrapper stack layout.
# The relative wrapper is entered at $1373 and executes both pushes first.
# In-memory substitution applies in the read callback only; archive unchanged.
jumps=((0x131d,0x1343,2),(0x1375,0x139d,6))
patch={}
for pc,target,sp_arg in jumps:
 assert rom[pc:pc+2]==bytes((0xf8,sp_arg))
 assert -128<=target-(pc+2)<=127
 patch[pc]=0x18
 patch[pc+1]=(target-(pc+2)) & 255
assert len(patch)==4
readmem=fn("GB_read_memory",U8,P,U16)

def trial(root,tag_start,fixed):
 g=init(alloc(),2)
 pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
 blank=c.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex("F3 C3 FC 00");boot[252:]=bytes.fromhex("3E 01 E0 50")
 buf=c.create_string_buffer(bytes(boot));bootload(g,buf,256);turbo(g,True,True)
 r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 for ad in range(0xc000,0xc040):write(g,ad,0)
 for ad in range(0xc400,0xc600):write(g,ad,0x5a)
 for ad,val in ((0xc036,0),(0xc037,0xc4),(0xc038,0),(0xc039,0xc4)):write(g,ad,val)
 base=0 if root==0x131d else 0x01020304
 for i,v in enumerate(base.to_bytes(4,"little")):write(g,0xc00a+i,v)
 initial_tag=0
 # Baseline same original failure case from R21, corrected sequence additionally
 # tests initial tag equal, partial failures, successes, new and wide LBAs.
 cases=([(0x1234,211,0,1),(0x1234,211,0,2),(0x1235,211,0,3),(0x1235,211,0,4)]
        if not fixed else [(0,211,0,1),(0,211,0,2),(0,0,512,3),(0,0,512,4),
          (0x1234,211,64,5),(0x1234,0,512,6),(0x1234,0,512,7),
          (0x1234,211,0,8),(0x1234,0,512,9),(0x1235,0,512,10),
          (0x12345678,0,512,11),(0x12345678,211,0,12)])
 unexpected=[];blocked=[];status=0;stub=bytes((0x1e,0,0xc9))
 @RT
 def rd(_g,adr,v):
  if 0x131d<=adr<0x1408:return patch.get(adr,rom[adr]) if fixed else rom[adr]
  if 0xe5f<=adr<0xe62:return stub[adr-0xe5f]
  if adr<0x8000 or 0xa000<=adr<0xc000:unexpected.append(adr);return 0
  return v
 @WT
 def wr(_g,adr,v):
  if 0xc000<=adr<0xe000:return True
  blocked.append(adr);return False
 read_cb(g,rd);write_cb(g,wr)

 def wrbytes(addr,data):
  for i,v in enumerate(data):write(g,addr+i,v)
 def rdbytes(addr,count):return bytes(readmem(g,addr+i) for i in range(count))
 results=[]
 for lba,status,fill,pattern in cases:
  stub=bytes((0x1e,status,0xc9))
  sp=0xcfe0
  wrbytes(sp,bytes((0,0xc1))+lba.to_bytes(4,"little"))
  r.sp=sp;r.pc=root;r.af=0;r.bc=0;r.de=0;r.hl=0
  before=rdbytes(0xc400,512)
  expected=before
  calls=0;args_seen=[];run_calls=0;cycles=0
  for n in range(1000):
   if r.pc==0xc100:break
   if r.pc==0xe5f:
    calls+=1
    lower=rdbytes(r.sp+2,8)
    actual=(int.from_bytes(lower[:4],"little"),int.from_bytes(lower[4:6],"little"),int.from_bytes(lower[6:],"little"))
    args_seen.append(actual)
    assert actual==((lba+base)&0xffffffff,0xc400,1),actual
    assert calls==1
    # Script a lower routine completion: full success or partial/absent failure.
    # The actual owner code never touches a physical device.
    data=bytes((pattern+i*3)&255 for i in range(fill))
    wrbytes(0xc400,data)
    expected=data+before[fill:]
   assert 0x131d<=r.pc<0x1408 or 0xe5f<=r.pc<0xe62,hex(r.pc)
   cycles+=run(g);run_calls+=1
  assert r.pc==0xc100 and r.sp==sp+2
  tag=int.from_bytes(rdbytes(tag_start,4),"little")
  payload=rdbytes(0xc400,512)
  assert payload==expected
  raw_status=r.de&255
  results.append(dict(lba=lba,scripted_status=status,reported_status=raw_status,lower_calls=calls,
    lower_arguments=args_seen,tag=tag,buffer_changed=payload!=before,buffer_sha256=hashlib.sha256(payload).hexdigest(),
    steps=run_calls,reported_emulator_cycles=cycles,balanced_return=True))
  if fixed:
   assert raw_status==status and calls==1 and tag==lba
   assert (payload!=before)==bool(fill)
  else:
   assert tag==lba and not fill and before==payload
 assert not unexpected and not blocked
 if not fixed:
  assert [x["reported_status"] for x in results]==[211,0,211,0]
  assert [x["lower_calls"] for x in results]==[1,0,1,0]
 free(g);dealloc(g)
 return dict(wrapper=f"{root:04X}",repair=fixed,relative_base=base,records=results,
            blocked_non_wram_writes=len(blocked),unexpected_reads=len(unexpected))

before_archive=hashlib.sha256(args.archive.read_bytes()).hexdigest()
out={"prior_setup_git_blob":blob,"archive_sha256":before_archive,"owner_member_sha256":hashlib.sha256(rom).hexdigest(),
     "sameboy_sha256":libsha,"hardware_access":False,"firmware_image_output":False,
     "repair_modified_instruction_bytes":len(patch),"extra_scratch_bytes":0,"cache_policy":"always-dispatch/preserve-stock-request-tag-metadata",
     "trials":[trial(root,tag,fixed) for root,tag in ((0x131d,0xc012),(0x1373,0xc016)) for fixed in (False,True)]}
assert hashlib.sha256(args.archive.read_bytes()).hexdigest()==before_archive
assert hashlib.sha256(rom).hexdigest()==out["owner_member_sha256"]
out["archive_unchanged"]=True
print(json.dumps(out,indent=2))
