#!/usr/bin/env python3
"""Replay exact owner-archive cache wrapper using synthetic failing read stub."""
# Reuse setup, without executing token replay trials.
from token_helper_replay import *
def trial(root,tag_start):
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
 readmem=fn("GB_read_memory",U8,P,U16)
 # synthetic buffer and tag, second wrapper also needs geometry/base words.
 for ad in range(0xc000,0xc040):write(g,ad,0)
 for ad in range(0xc400,0xc600):write(g,ad,0x5a)
 for ad,val in [(0xc036,0),(0xc037,0xc4),(0xc038,0),(0xc039,0xc4)]:write(g,ad,val)
 stub=bytes.fromhex("1E D3 C9");unexpected=[];blocked=[]
 @RT
 def rd(_g,a,v):
  if 0x131d<=a<0x1408:return rom[a]
  if 0xe5f<=a<0xe62:return stub[a-0xe5f]
  if a<0x8000 or 0xa000<=a<0xc000:unexpected.append(a);return 0
  return v
 @WT
 def wr(_g,a,v):
  if 0xc000<=a<0xe000:return True
  blocked.append(a);return False
 read_cb(g,rd);write_cb(g,wr)
 results=[]
 for lba in (0x1234,0x1234,0x1235,0x1235):
  sp=0xcfe0
  for i,b in enumerate(bytes([0,0xc1])+lba.to_bytes(4,"little")):write(g,sp+i,b)
  r.sp=sp;r.pc=root;r.af=0;r.bc=0;r.de=0;r.hl=0
  calls=0
  for n in range(1000):
   if r.pc==0xc100:break
   if r.pc==0xe5f:calls+=1
   assert 0x131d<=r.pc<0x1408 or 0xe5f<=r.pc<0xe62,hex(r.pc)
   run(g)
  assert r.pc==0xc100 and r.sp==sp+2
  tag=int.from_bytes(bytes(readmem(g,tag_start+i) for i in range(4)),"little")
  results.append(dict(lba=lba,reported_status=r.de&255,scripted_read_calls=calls,cache_tag=tag,buffer_unchanged=all(readmem(g,0xc400+i)==0x5a for i in range(512))))
 assert not unexpected and not blocked
 assert [x["reported_status"] for x in results]==[211,0,211,0]
 assert [x["scripted_read_calls"] for x in results]==[1,0,1,0]
 assert all(x["buffer_unchanged"] for x in results)
 free(g);dealloc(g)
 return dict(wrapper=f"{root:04X}",records=results)
print(json.dumps({"synthetic_failed_read_stub":True,"hardware_access":False,"trials":[trial(0x131d,0xc012),trial(0x1373,0xc016)]},indent=2))
