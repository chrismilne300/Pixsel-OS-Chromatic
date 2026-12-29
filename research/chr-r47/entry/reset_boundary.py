"""Native captured reset-helper and launch prefix, offline only. The stock
command helper 0DBB is intercepted. Reuse R43 Native callback bindings.
No ROM output, no physical write, no underlying SD command executed."""
import hashlib,sys
from pathlib import Path
src=Path(__file__).parent/'prior'/'entry_replay_new_lib.py'
raw=src.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='965eb8422c1849dc9cd79491a8f711b6281ffeae'
prefix=raw.decode().split('def test(model,case):')[0]
prefix=prefix.replace('55bec4ef41abd1f8bc6785516a1781811fe7598a1d1843b459a4aaa5f613e19d','b4230b22d5e35db7640678cb3af239cf65e84b74a84e1258e8de49e598878245')
exec(compile(prefix,str(src),'exec'),globals())
def test(model,entry,arg,flag,responses,expected):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 try:
  blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
  boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
  for _ in range(20):
   if r.pc==0x100:break
   run(g)
  assert r.pc==0x100
  write(g,0xdf00,0x50);write(g,0xdf01,0xc0);write(g,0xdf02,arg);write(g,0xc129,flag)
  write(g,0xd97c,0x34);write(g,0xd97d,0x12)
  r.sp=0xdf00;r.af=0;r.pc=entry
  blocked=[];commands=[];steps=[];intercepted=[];status=None
  @RT
  def rd(_g,a,v):
   if a<0x8000:return rom[a]
   if 0xa000<=a<0xc000:blocked.append(['read',a,r.pc]);return 0
   return v
  @WT
  def wr(_g,a,v):
   if a<0x8000 or 0xa000<=a<0xc000:blocked.append(['write',a,v,r.pc]);return False
   return True
  rdset(g,rd);wrset(g,wr)
  def ret():
   r.pc=read(g,r.sp)|(read(g,r.sp+1)<<8);r.sp+=2
  end=0x550d if entry==0x54f9 else 0xc050
  for _ in range(300):
   if r.pc==end:break
   assert not blocked,blocked
   if r.pc==0x0dbb:
    args=[read(g,r.sp+i) for i in range(2,7)]
    assert args==[0x40,0,0,0,0],args
    assert len(commands)<len(responses)
    r.de=(r.de&0xff00)|responses[len(commands)]
    commands.append(args);ret();continue
   if r.pc in (0x73f8,0x084c):
    assert entry==0x54f9;intercepted.append(hex(r.pc));ret();continue
   if r.pc==0x5507:status=r.de&255
   assert 0x14ba<=r.pc<=0x1504 or entry==0x54f9 and 0x54f9<=r.pc<=0x550c,hex(r.pc)
   steps.append(r.pc);run(g)
  else:raise AssertionError('instruction cap')
  assert not blocked and len(commands)==len(responses)
  if entry==0x54f9:
   assert status==expected and (r.de&255)==0x12,(status,r.de)
   assert intercepted==['0x73f8','0x84c']
  else:
   status=r.de&255;assert status==expected and r.sp==0xdf02,(status,r.sp)
  return dict(model=model,entry=f'{entry:04X}',arg=arg,mode_flag=flag,mocked_command_response=responses,sameboy_steps=len(steps),mocked_commands=len(commands),reset_status=status,stop_pc=f'{end:04X}',final_e=r.de&255,blocked_aperture_accesses=len(blocked),physical_access=False)
 finally:free(g);dealloc(g)
cases=[(0x14ba,0,0,[],0),(0x14ba,0,1,[1],0),(0x14ba,0,1,[0,1],0),(0x14ba,0,1,[0,0],0xc0),(0x14ba,1,0,[0,0],0xc0),(0x54f9,0,0,[],0),(0x54f9,0,1,[1],0),(0x54f9,0,1,[0,1],0),(0x54f9,0,1,[0,0],0xc0)]
out=[test(m,*c) for m in (2,517) for c in cases]
print(json.dumps(dict(scope='native exact reset-helper and launch prefix, command callee mocked; no device access',capture_sha256=sha(rom),sameboy_sha256=sha(lib.read_bytes()),cases=len(out),results=out),indent=2))
