"""R49 native stock settings and boot failure dispatch, no hardware.
Reuse exact R43 SameBoy callback binding source; its vendor input stays private.
"""
import sys, hashlib
from pathlib import Path
src=Path(sys.argv[3])
raw=src.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='965eb8422c1849dc9cd79491a8f711b6281ffeae'
prefix=raw.decode().split('def test(model,case):')[0]
prefix=prefix.replace('55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d','b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245')
exec(compile(prefix,str(src),'exec'),globals())

def start(model):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 for _ in range(20):
  if r.pc==0x100:break
  run(g)
 assert r.pc==0x100
 return g,pix,r

def settings(model,sig):
 g,pix,r=start(model)
 try:
  # Exact allocation request 00D7 from menu's D979/D97A=1800:
  # allocator 4CC4 returns C179 + (1800-00D7)=D8A2. Seed pointer as its prior result.
  dst=0xd8a2
  for a,v in [(0xdf00,0x50),(0xdf01,0xc0),(0xd97c,dst&255),(0xd97d,dst>>8)]:write(g,a,v)
  r.sp=0xdf00;r.pc=0x5da5
  # Deterministic synthetic settings bytes. Both signature bytes required.
  source=bytes((i*31+7)&255 for i in range(213))+bytes(sig)
  selectors=[];current=None;bank=None;reads=[];writes=[];unexpected=[];n=0
  @RT
  def rd(_g,a,v):
   if a<0x8000:return rom[a]
   if 0xa000<=a<0xa0d7:
    assert bank==0x17
    reads.append(a);return source[a-0xa000]
   if 0xa000<=a<0xc000:unexpected.append(('rd',a));return 0
   return v
  @WT
  def wr(_g,a,v):
   nonlocal current,bank
   if a==0xbf00:current=v;selectors.append((a,v));return False
   if a==0xbf80:
    if current==5:bank=v
    selectors.append((a,v));return False
   if 0xa000<=a<0xa0d7:
    assert bank==0x17
    writes.append((a,v));return False
   if a<0x8000 or 0xa000<=a<0xc000:unexpected.append(('wr',a,v));return False
   return True
  rdset(g,rd);wrset(g,wr)
  for _ in range(50000):
   if r.pc in [0xc050,0x5e22]:break
   assert not unexpected,unexpected
   run(g);n+=1
  else:raise AssertionError(('cap',hex(r.pc)))
  assert reads==list(range(0xa000,0xa0d7))
  valid=sig==(0x55,0xaa)
  one_select=[(0xbf00,4),(0xbf80,3),(0xbf00,6),(0xbf80,0),(0xbf00,5),(0xbf80,0x17)]
  expected=bytearray(215);expected[:3]=bytes((1,7,3));expected[-2:]=bytes((0x55,0xaa))
  assert not unexpected
  assert selectors==one_select*(1 if valid else 2),selectors
  assert r.pc==(0xc050 if valid else 0x5e22)
  assert bytes(read(g,dst+i) for i in range(215))==(source if valid else expected)
  assert writes==([] if valid else list(zip(range(0xa000,0xa0d7),expected)))
  return dict(model=model,entry='5DA5',synthetic_signature=bytes(sig).hex(),native_steps=n,
   stop_pc=f'{r.pc:04X}',settings_reads=len(reads),blocked_settings_writes=len(writes),
   blocked_selector_writes=len(selectors),default_payload_sha256=sha(expected) if not valid else None,
   physical_access=False)
 finally:free(g);dealloc(g)

def dispatcher(model,status):
 g,pix,r=start(model)
 try:
  r.sp=0xdf00;r.pc=0x4b34;r.bc=0x1234;n=0;blocked=[];entry_calls=0
  @RT
  def rd(_g,a,v):
   if a<0x8000:return rom[a]
   if 0xa000<=a<0xc000:blocked.append(('read',a));return 0
   return v
  @WT
  def wr(_g,a,v):
   if a<0x8000 or 0xa000<=a<0xc000:blocked.append(('write',a,v));return False
   return True
  rdset(g,rd);wrset(g,wr)
  expected={0:0x08cd,0xc0:0x54f9,0xc1:0x6c50,0xd3:0x6c50}[status]
  for _ in range(50):
   if r.pc==expected:break
   assert not blocked,blocked
   if r.pc==0x4b78:
    entry_calls+=1
    r.de=(r.de&0xff00)|status
    r.pc=read(g,r.sp)|(read(g,r.sp+1)<<8);r.sp+=2
    continue
   assert 0x4b34<=r.pc<0x4b69,hex(r.pc)
   run(g);n+=1
  else:raise AssertionError(('cap',hex(r.pc)))
  assert entry_calls==1 and not blocked
  return dict(model=model,entry='4B34',mocked_menu_init_status=f'{status:02X}',
   stop_before=f'{r.pc:04X}',native_steps=n,intercepted_startup_calls=entry_calls,
   physical_access=False)
 finally:free(g);dealloc(g)
def cache(model,entry,status):
 g,pix,r=start(model)
 try:
  key=0xc136 if entry==0x1741 else 0xc13a
  bufptr=0xc15a if entry==0x1741 else 0xc15c
  for a,v in [(bufptr,0x00),(bufptr+1,0xc8)]+[(key+i,0xff) for i in range(4)]+[(0xc12e+i,0) for i in range(4)]:write(g,a,v)
  blocked=[];n=0;calls=[];out=[]
  @RT
  def rd(_g,a,v):
   if a<0x8000:return rom[a]
   if 0xa000<=a<0xc000:blocked.append(('read',a));return 0
   return v
  @WT
  def wr(_g,a,v):
   if a<0x8000 or 0xa000<=a<0xc000:blocked.append(('write',a,v));return False
   return True
  rdset(g,rd);wrset(g,wr)
  for lba in (0x40,0x40,0x41):
   # stack return + 4-byte little-endian sector
   arg=bytes((0x50,0xc0))+lba.to_bytes(4,'little')
   for i,v in enumerate(arg):write(g,0xdf00+i,v)
   r.sp=0xdf00;r.pc=entry
   before=len(calls)
   for _ in range(500):
    if r.pc==0xc050:break
    assert not blocked,blocked
    if r.pc==0x1283:
     args=bytes(read(g,r.sp+i) for i in range(2,10))
     assert args[:4]==lba.to_bytes(4,'little') and args[4:]==b'\x00\xc8\x01\x00',args.hex()
     assert bytes(read(g,key+i) for i in range(4))==lba.to_bytes(4,'little')
     calls.append(lba);r.de=(r.de&0xff00)|status
     r.pc=read(g,r.sp)|(read(g,r.sp+1)<<8);r.sp+=2
     continue
    assert entry<=r.pc<=(0x1796 if entry==0x1741 else 0x182b),hex(r.pc)
    run(g);n+=1
   else:raise AssertionError(('cache cap',hex(r.pc)))
   out.append(dict(lba=lba,result=r.de&255,intercepted_reads=len(calls)-before))
  assert out==[dict(lba=64,result=status,intercepted_reads=1),dict(lba=64,result=0,intercepted_reads=0),dict(lba=65,result=status,intercepted_reads=1)] and not blocked
  return dict(model=model,entry=f'{entry:04X}',mocked_read_status=f'{status:02X}',requests=out,native_steps=n,physical_access=False)
 finally:free(g);dealloc(g)
results=[settings(m,s) for m in (2,517) for s in ((0x55,0xaa),(0x55,0x00),(0,0xaa),(0xff,0xff))]
results.extend(dispatcher(m,s) for m in (2,517) for s in (0,0xc0,0xc1,0xd3))
results.extend(cache(m,a,s) for m in (2,517) for a in (0x1741,0x1797) for s in (0,0xd3))
print(json.dumps(dict(scope='exact stock CPU callback replay; settings source synthetic; dispatcher init and cache transport mocked; no cart effects forwarded',capture_sha256=sha(rom),sameboy_sha256=sha(lib.read_bytes()),cases=len(results),native_steps=sum(x['native_steps'] for x in results),results=results),indent=2))
