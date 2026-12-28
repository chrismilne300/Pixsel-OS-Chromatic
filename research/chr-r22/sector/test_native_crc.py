#!/usr/bin/env python3
"""Native checker qualification with prior R02 reference implementation."""
from replay_setup import *
from native_crc import make_crc_checker
from chr_r02_sector_model import fixture,verified_sector,ReadFault
from binascii import crc_hqx
assert sha(Path(__file__).with_name("chr_r02_sector_model.py").read_bytes())=="ea4de4badaa48390fcdde8d0c12b0c7e4566dfaf8a29eb1e3bbdc862cd13459d"
checker=make_crc_checker()
def trial(payload,trailer):
 g=init(alloc(),2);pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
 image=bytearray(32768);image[0x4000:0x4000+len(checker)]=checker
 blank=c.create_string_buffer(bytes(image));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex("F3 C3 FC 00");boot[252:]=bytes.fromhex("3E 01 E0 50")
 buf=c.create_string_buffer(bytes(boot));bootload(g,buf,256);turbo(g,True,True)
 r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 for i,b in enumerate(payload+trailer):write(g,0xc400+i,b)
 for i,b in enumerate(bytes([0,0xc1])):write(g,0xcfe0+i,b)
 r.pc=0x4000;r.sp=0xcfe0;r.hl=0xc400
 writes=[];reads=[]
 @RT
 def rd(_g,a,v):
  if 0xc400<=a<0xc602:reads.append(a)
  return v
 @WT
 def wr(_g,a,v):
  writes.append(a);return 0xcfd0<=a<0xcfe0
 read_cb(g,rd);write_cb(g,wr)
 for steps in range(80000):
  if r.pc==0xc100:break
  assert 0x4000<=r.pc<0x4000+len(checker),hex(r.pc)
  run(g)
 s=r.af>>8;computed=r.de
 assert r.pc==0xc100 and r.sp==0xcfe2
 assert all(0xcfd0<=a<0xcfe0 for a in writes)
 assert reads[:512]==list(range(0xc400,0xc600))
 expected=crc_hqx(payload,0)
 assert computed==expected
 assert s==(0 if trailer==expected.to_bytes(2,"big") else 1)
 f=fixture(block=payload,data=b"\xff\xfe"+payload+trailer)
 try:verified_sector(7,True,f);oracle=True
 except ReadFault:oracle=False
 assert oracle==(s==0)
 rec=dict(crc=f"{computed:04X}",status=s,steps=steps,payload_reads=512,trailer_reads=len(reads)-512,stack_writes=len(writes),outside_stack_writes=0,oracle_agrees=True)
 free(g);dealloc(g);return rec
if __name__=="__main__":
 results=[]
 for name,p in [("zero",bytes(512)),("ones",bytes([255])*512),("ramp",bytes(i%256 for i in range(512))),("pattern",bytes((i*17+3)%256 for i in range(512)))]:
  crc=crc_hqx(p,0).to_bytes(2,"big")
  for change,t in [("correct",crc),("bad_high",bytes([crc[0]^1,crc[1]])),("bad_low",bytes([crc[0],crc[1]^1]))]:
   result=trial(p,t);results.append(dict(vector=name,case=change,**result))
 print(json.dumps(dict(sameboy_sha256=sha(lp.read_bytes()),checker_bytes=len(checker),checker_sha256=sha(checker),trials=results,hardware_access=False),indent=2))
