#!/usr/bin/env python3
"""Owner archive + isolated SameBoy replay only. No image is created or written.
Synthetic callback address 0x7000+ has no qualified on-device placement.
Usage: python3 r22_repair_replay.py OWNER.zip libsameboy.so
Requires R21 token_helper_replay.py beside this file with its SameBoy hash updated
to the pinned build below (all other archive/hash checks unchanged).
"""
from token_helper_replay import *
from itertools import chain
def H(s): return bytes.fromhex(s)
# Runtime-only slices from owner supplied ROM. This is not a replacement OS.
def patch():
 d={}
 def old(start,end):
  d.update((start+i,v) for i,v in enumerate(rom[start:end]))
 def put(start,b):
  d.update((start+i,v) for i,v in enumerate(b))
 def jp(start,dst):
  put(start,bytes((0xc3,dst&255,dst>>8)))
 for lo,hi in [(0x213,0x214),(0x3ae,0x3bc),(0x3f5,0x430),(0x430,0x453),(0xfdd,0x101b)]:
  old(lo,hi)
 # Token error: retain one pop only, set carry on timeout.
 assert rom[0x42b]==0xc1
 put(0x42b,H('37'))
 # Copy helper: same entry and stock copy, with checked count + RET C.
 assert rom[0x430:0x437]==H('D1 E1 C1 C5 E5 D5 CD')
 jp(0x430,0x7000)
 # Reuse stack prefix, then count validation; invalid path has no mode writes.
 put(0x7000,rom[0x430:0x436])
 put(0x7006,H('78 B7 20 04 79 B7 20 04 1E D3 37 C9'))
 # original body through CALL token; insert RET C before first payload read.
 put(0x7012,rom[0x436:0x442])
 assert rom[0x43f:0x442]==H('CD 17 04')
 put(0x701e,H('D8'))
 # Copy original remainder verbatim: both relative branches remain in block
 # except sector loop, which targets the pre-token dummy; adjust its displacement.
 tail=bytearray(rom[0x442:0x453])
 assert tail[9:11]==H('20 F1'),tail.hex()
 tail[10]-=1
 put(0x701f,tail)
 # Bounded ready: identical status bit, finite 65536 checks, preserved BC.
 assert rom[0x3f5:0x3fd]==H('FA 00 BF E6 40 28 F9 C9')
 jp(0x3f5,0x7050)
 put(0x7050,H('C5 01 00 00 FA 00 BF E6 40 20 09 0D 20 F6 05 20 F3 C1 37 C9 C1 C9'))
 # Byte wrapper: same TX, bounded wait, no RX on timeout, carry/E status.
 jp(0x3ae,0x7080)
 put(0x7080,rom[0x3ae:0x3b7])
 put(0x7089,H('38 05'))
 put(0x708b,rom[0x3b7:0x3bc])
 put(0x7090,H('1E D3 37 C9'))
 # Stop wrapper normalized E/CF; its vendor command is an explicit fixture stub.
 put(0x70a0,H('1E 00 CD DD 0F 7B B7 C8 37 C9'))
 return d
code=patch()
print('scratch source active',file=sys.stderr)
def test(kind,case,entry,words=(),data=(),ready=None,cursor=None,cmd_status=0):
 g=init(alloc(),2)
 pix=(c.c_uint32*(160*144))();pixset(g,pix);rgb_set(g,rgb)
 load(g,c.create_string_buffer(bytes(32768)),32768)
 boot=bytearray(256);boot[:4]=H('F3 C3 FC 00');boot[252:]=H('3E 01 E0 50')
 bootload(g,c.create_string_buffer(bytes(boot)),256);turbo(g,True,True)
 r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 sp=0xcfe0
 for i,w in enumerate((0xc100,)+tuple(words)):
  write(g,sp+2*i,w&255);write(g,sp+2*i+1,w>>8)
 for i in range(1024):write(g,0xc400+i,0x5a)
 if cursor:
  for i,v in enumerate(cursor):write(g,0xc001+i,v)
 r.sp=sp;r.pc=entry;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
 reads=0;status_reads=0;blocked=[];unexpected=[];pcs=Counter();payload_writes=[]
 fixture=dict(code)
 fixture.update({0xb0f:0x1e,0xb10:cmd_status,0xb11:0xc9})
 fixture.update({a:rom[a] for a in chain(range(0x225,0x228),range(0x3ce,0x3f5))})
 @RT
 def rd(_g,a,v):
  nonlocal reads,status_reads
  if a in fixture:return fixture[a]
  if a==0xbe00:
   reads+=1;return data[reads-1] if reads<=len(data) else 0xff
  if a==0xbf00:
   status_reads+=1;return 0x40 if ready and status_reads>=ready else 0
  if a<0x8000 or 0xa000<=a<0xc000:
   unexpected.append(a);return 0
  return v
 @WT
 def wr(_g,a,v):
  if 0xc000<=a<0xe000:
   if 0xc400<=a<0xc800:payload_writes.append((a,v))
   return True
  blocked.append((a,v));return False
 read_cb(g,rd);write_cb(g,wr)
 for steps in range(1,700000):
  if r.pc==0xc100:break
  assert r.pc in fixture,(kind,case,hex(r.pc),steps)
  pcs[r.pc]+=1;run(g)
 assert not unexpected and r.pc==0xc100,(case,unexpected,hex(r.pc),steps)
 read=fn('GB_read_memory',U8,P,U16)
 result=dict(kind=kind,case=case,steps=steps-1,token_data_reads=reads,ready_reads=status_reads,return_address=f'{r.pc:04X}',stack_balanced=r.sp==sp+2,bc=f'{r.bc:04X}',e=r.de&255,carry=bool(r.af&0x10),cleanup_entries=pcs[0x40b],command_stub_entries=pcs[0xb0f],blocked_cart_writes=len(blocked),payload_writes=len(payload_writes),payload_sha256=sha(bytes(read(g,0xc400+i) for i in range(1024))),cursor=[read(g,0xc001+i) for i in range(4)] if cursor else None)
 assert result['stack_balanced'],result
 assert all(a<0x8000 or 0xa000<=a<0xc000 for a,v in blocked),blocked
 free(g);dealloc(g);return result
if __name__=='__main__':
 results=[]
 def record(*args,**kw):
  r=test(*args,**kw);results.append(r);print(r['kind'],r['case'],file=sys.stderr);return r
 for t in (1,17,65536,None):
  r=record('token',str(t),0x417,data=([255]*(t-1)+[254]) if t else [])
  assert r['carry']==(t is None) and r['bc']=='1234'
  assert r['token_data_reads']==(t or 65536)
  assert r['e']==(0xd3 if t is None else 0x78)
  assert r['cleanup_entries']==(1 if t is None else 0)
 payload=list(range(256))*2
 for case,count,data,n,err in [('valid',1,[255,254]+payload+[255],512,False),('missing-first',1,[],0,True),('missing-second',2,[255,254]+payload+[255],512,True),('invalid-zero',0,[],0,True),('invalid-high',256,[],0,True),('valid-two',2,([255,254]+payload+[255])*2,1024,False)]:
  r=record('copy',case,0x430,words=(0xc400,count),data=data)
  assert r['payload_writes']==n and (r['e']==0xd3)==err,r
  assert r['payload_sha256']==sha(bytes(payload*(n//512)+[0x5a]*(1024-n))),r
  assert r['cleanup_entries']==(0 if case.startswith('invalid') else 1),r
  assert r['token_data_reads']==(0 if case.startswith('invalid') else 1+65536 if case=='missing-first' else 515+1+65536 if case=='missing-second' else 515*(n//512)),r
 for t in (1,17,65536,None):
  r=record('ready',str(t),0x3f5,ready=t)
  assert r['carry']==(t is None) and r['bc']=='1234' and r['ready_reads']==(t or 65536),r
  r=record('byte',str(t),0x3ae,words=(0x77,),ready=t,data=[0x42])
  assert r['carry']==(t is None) and r['ready_reads']==(t or 65536),r
  assert r['e']==(0xd3 if t is None else 0x42) and r['token_data_reads']==(0 if t is None else 1) and r['blocked_cart_writes']==1,r
 for case,cur,st in [('inactive',[255]*4,0xd3),('active-success',[1,2,3,4],0),('active-error',[1,2,3,4],0xd3)]:
  r=record('stop',case,0x70a0,cursor=cur,cmd_status=st)
  assert r['e']==(0 if case=='inactive' else st) and r['carry']==(case=='active-error'),r
  assert r['cursor']==[255]*4 and r['command_stub_entries']==(case!='inactive'),r
 print(json.dumps(dict(archive_sha256=sha(a.read_bytes()),rom_sha256=sha(rom),sameboy_sha256=sha(lp.read_bytes()),physical_hardware=False,effective_cart_writes=0,synthetic_out_of_line_addresses=True,production_ready=False,trials=results),indent=2))
