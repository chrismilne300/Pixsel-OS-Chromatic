#!/usr/bin/env python3
"""Actual archived low-level buffer read with an inert scripted stream.
No device or output ROM. Cart writes blocked. Only a synthetic success token:
not physical register/CRC semantics. Uses exact R21 replay setup."""
from replay_setup import *
from binascii import crc_hqx
def trial(data,reference,trailer):
 g=init(alloc(),2);pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
 blank=c.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex("F3 C3 FC 00");boot[252:]=bytes.fromhex("3E 01 E0 50")
 buf=c.create_string_buffer(bytes(boot));bootload(g,buf,256);turbo(g,True,True)
 r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 # Ordinary read subroutine ABI: return, destination, count.
 for i,b in enumerate(bytes.fromhex("00 c1 00 c4 01 00")):write(g,0xcfe0+i,b)
 for i in range(514):write(g,0xc3ff+i,0xa5)
 r.sp=0xcfe0;r.pc=0x430;r.af=r.bc=r.de=r.hl=0
 stream=bytes([0xff,0xfe])+data+trailer
 reads=[];unexpected=[];blocked=[];pcs=Counter()
 @RT
 def rd(_g,a,v):
  if 0x3fd<=a<0x453 or a==0x213:return rom[a]
  if a==0xbe00:
   index=len(reads);reads.append(r.pc)
   if index>=len(stream):unexpected.append(a);return 0
   return stream[index]
  if a<0x8000 or 0xa000<=a<0xc000:unexpected.append(a);return 0
  return v
 @WT
 def wr(_g,a,v):
  if 0xc000<=a<0xe000:return True
  blocked.append(a);return False
 read_cb(g,rd);write_cb(g,wr)
 for steps in range(10000):
  if r.pc==0xc100:break
  assert 0x3fd<=r.pc<0x453,hex(r.pc)
  pcs[r.pc]+=1;run(g)
 assert r.pc==0xc100 and r.sp==0xcfe2 and not unexpected
 readmem=fn("GB_read_memory",U8,P,U16)
 got=bytes(readmem(g,0xc400+i) for i in range(512))
 assert got==data and readmem(g,0xc3ff)==readmem(g,0xc600)==0xa5
 assert len(reads)==515 and r.de&255==0 and len(blocked)==4
 result=dict(vendor_status=r.de&255,stream_reads=len(reads),payload_copies=512,
   trailer_reads=len(reads)-514,guard_bytes_ok=True,payload_crc16=f"{crc_hqx(got,0):04X}",
   expected_crc16=f"{crc_hqx(reference,0):04X}",complete_reference_match=got==reference,
   fixture_trailer_available=trailer.hex(),trailer_fully_observed=len(reads)-514==len(trailer),
   effective_cart_writes=0,blocked_cart_writes=len(blocked))
 free(g);dealloc(g);return result
if __name__=="__main__":
 ref=bytes((i*17+3)%256 for i in range(512))
 crc=crc_hqx(ref,0).to_bytes(2,"big")
 bad=ref[:123]+bytes([ref[123]^1])+ref[124:]
 trials={"correct":trial(ref,ref,crc),"bad_trailer":trial(ref,ref,bytes([0,0])),
   "corrupt_payload":trial(bad,ref,crc),"second_trailer_only_changed":trial(ref,ref,crc[:1]+bytes([crc[1]^1]))}
 assert trials["bad_trailer"]["vendor_status"]==trials["corrupt_payload"]["vendor_status"]==0
 assert not trials["corrupt_payload"]["complete_reference_match"]
 assert all(not t["trailer_fully_observed"] for t in trials.values())
 print(json.dumps({"archive_sha256":sha(a.read_bytes()),"sameboy_sha256":sha(lp.read_bytes()),"trials":trials,"physical_hardware_qualified":False},indent=2))
