"""Continuous native capture lifecycle and native sticky gate, callback-only."""
from raw_native import *
from adapt import adapt
patch,_=adapt(rom);H=bytes.fromhex
def add(a,s):patch.update((a+i,v) for i,v in enumerate(H(s)))
def gate(a,target):
 code=H('FAF2C1B728031EE1C9F8002AEAF0C17EEAF1C136722B3640')+bytes([0xc3])+target.to_bytes(2,'little')
 patch.update((a+i,v) for i,v in enumerate(code))
gate(0x7200,0x1283);gate(0x7220,0x7040)
add(0x7240,'7BB728053E01EAF2C121F0C12A666FE9')
def sector(n):return bytes((i*3+n)&255 for i in range(512))
def sequence(model,mode,requests):
 g=init(alloc(),model);pix=(C.c_uint32*(160*144))();setpix(g,pix);setrgb(g,rgb);turbo(g,True,True)
 blank=C.create_string_buffer(bytes(32768));load(g,blank,32768)
 boot=bytearray(256);boot[:4]=H('F3C3FC00');boot[252:]=H('3E01E050');bb=C.create_string_buffer(bytes(boot));bootload(g,bb,256);r=reg(g).contents
 def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
 def u16(a):return int.from_bytes(mem(a,2),'little')
 code=((0x219,0x22e),(0x3ae,0x453),(0xf54,0x1017),(0x1246,0x1343),(0x1401,0x143c))
 def allowed(a):return a in patch or any(lo<=a<hi for lo,hi in code)
 try:
  for _ in range(20):
   if r.pc==0x100:break
   run(g)
  assert r.pc==0x100
  sp=0xdf00;dst=0xc400;ret=0xc200
  for i in range(4):write(g,0xc125+i,255)
  for a,v in [(0xc129,0),(0xc1f2,0)]:write(g,a,v)
  active=None;tx=None;state='idle';next_lba=None;s213=rom[0x213];errors=[];records=[];setup=False
  @RT
  def rd(_g,a,v):
   nonlocal state,next_lba
   if a==0x203:return 1
   if a==0x213:return s213
   if a in patch:return patch[a]
   if allowed(a):return rom[a]
   if a==0xbf00:
    if active is not None:
     active['ready']+=1;active['last_ready']+=1
     fail=tx['fault']
     if fail in ('start_tx','start_rx') and active['cmd']==82 and len(active['wire'])==(1 if fail=='start_tx' else 9):return 0
     if fail in ('stop_tx','stop_rx') and active['cmd']==76 and len(active['wire'])==(1 if fail=='stop_tx' else 9):return 0
     return 0x40
    if state=='stop_pending':
     tx['post_ready']+=1
     if tx['fault']=='stop_busy' or tx['post_ready']<3:return 0
     state='idle';next_lba=None;return 0x40
    errors.append(('unexpected readiness',state,hex(r.pc)));return 0
   if a==0xbe00:
    if active is not None:
     active['rx']+=1;p=bytes(active['wire']);expected=b'\xff'+bytes([active['cmd']])+active['arg'].to_bytes(4,'big')+b'\xff'*3
     if p!=expected or active['rx']!=1:errors.append(('packet',p.hex(),expected.hex()));return 1
     if active['cmd']==82:
      if state!='idle':errors.append(('start outside idle',state));return 1
      if tx['fault']=='start_status':return 1
      state='reading';next_lba=active['arg'];return 0
     if active['cmd']==76:
      if state!='reading':errors.append(('stop outside reading',state));return 1
      if tx['fault']=='stop_status':return 0xd3
      state='stop_pending';return 0
     errors.append(('unapproved command',active['cmd']));return 1
    if state!='reading':errors.append(('data outside read',state));return 255
    tx['nread']+=1
    if tx['nread']==1:
     tx['source']=next_lba;tx['stream']=b'' if tx['fault']=='token' else b'\xff\xfe'+sector(next_lba)+b'\xff'
    n=tx['nread'];v=tx['stream'][n-1] if n<=len(tx['stream']) else 255
    if n==515:next_lba+=1
    return v
   if a<0x8000 or 0xa000<=a<0xc000:errors.append(('unapproved read',hex(a),hex(r.pc)));return 0
   return v
  @WT
  def wr(_g,a,v):
   nonlocal s213
   if 0xc000<=a<0xe000:
    if setup:return True
    if dst<=a<dst+512:tx['written'].append((a,v))
    elif not(0xc125<=a<=0xc129 or 0xc1f0<=a<=0xc1f2 or sp-128<=a<=sp+10):errors.append(('escaped WRAM',hex(a),hex(r.pc)))
    return True
   tx['blocked']+=1
   if a==0x213:s213=v
   elif a==0xbe00:
    if active is None:errors.append(('unsolicited tx',hex(r.pc)))
    else:active['wire'].append(v);active['last_ready']=0
   elif a not in (0xbf00,0xbf80):errors.append(('unapproved write',hex(a),hex(r.pc)))
   return False
  rdset(g,rd);wrset(g,wr)
  for kind,lba,fault,e_expected,expected_cmds in requests:
   initial=state;cursor=int.from_bytes(mem(0xc125,4),'little')
   sticky=read(g,0xc1f2);tx=dict(kind=kind,lba=lba,fault=fault,nread=0,stream=b'',source=None,written=[],commands=[],blocked=0,post_ready=0)
   if not sticky:assert cursor==(next_lba if state=='reading' else 0xffffffff)
   setup=True
   for i in range(1024):write(g,dst+i,0x5a)
   write(g,dst-1,0xa5)
   for i,w in enumerate((ret,lba&65535,lba>>16,dst,1)):write(g,sp+2*i,w&255);write(g,sp+2*i+1,w>>8)
   setup=False;r.sp=sp;r.pc=0x7200 if kind=='read' else 0x7220;r.bc=0x1234;r.de=0xbe78;r.hl=0x9abc;r.af=0
   for step in range(2000000):
    if r.pc==ret:break
    assert not errors,errors[:10]
    if active is not None and r.pc==active['ret']:active['status']=r.de&255;active=None
    if r.pc==0xf54:
     assert active is None;cmd=read(g,r.sp+2);arg=int.from_bytes(mem(r.sp+3,4),'little')
     active=dict(cmd=cmd,arg=arg,ret=u16(r.sp),wire=[],rx=0,ready=0,last_ready=0);tx['commands'].append(active)
    assert allowed(r.pc),hex(r.pc);run(g)
   else:raise AssertionError(('time cap',hex(r.pc)))
   assert not errors and active is None and r.sp==sp+2,(errors,active,hex(r.sp))
   e=r.de&255;cur=int.from_bytes(mem(0xc125,4),'little')
   assert e==e_expected and [c['cmd'] for c in tx['commands']]==expected_cmds,(mode,kind,lba,fault,e,tx)
   assert read(g,0xc1f2)==bool(e)
   assert read(g,dst-1)==0xa5 and mem(dst+512,512)==b'\x5a'*512
   if e==0 and kind=='read':
    assert state=='reading' and cur==next_lba==lba+1 and tx['source']==lba and tx['nread']==515
    assert tx['written']==[(dst+i,v) for i,v in enumerate(sector(lba))] and mem(dst,512)==sector(lba)
   else:assert not tx['written'] and mem(dst,512)==b'\x5a'*512
   if kind=='close' and e==0:assert state=='idle' and cur==0xffffffff
   if e==0xe1:assert tx['blocked']==0 and tx['nread']==0 and state==initial
   if e!=0 and e!=0xe1:assert cur==0xffffffff
   for c in tx['commands']:c['wire']=bytes(c['wire']).hex()
   records.append(dict(kind=kind,lba=lba,fault=fault,e=e,cursor=cur,sticky=read(g,0xc1f2),source=tx['source'],nread=tx['nread'],copy_writes=len(tx['written']),blocked=tx['blocked'],post_ready=tx['post_ready'],initial_state=initial,final_state=state,commands=tx['commands'],steps=step,stack_balanced=True,guards=True,effective_cart_writes=0))
  return dict(model=model,mode=mode,records=records,final_state=state)
 finally:free(g);dealloc(g)
def readq(lba,fault=None,e=0,cmds=[82]):return ('read',lba,fault,e,cmds)
def closeq(fault=None,e=0,cmds=[76]):return ('close',0,fault,e,cmds)
healthy=[readq(30),readq(31,None,0,[]),readq(31,None,0,[76,82]),readq(70,None,0,[76,82]),closeq()]
cases={'healthy':healthy,'inactive_close':[closeq(None,0,[])],'first_token':[readq(10,'token',0xd3),readq(11,None,0xe1,[])],'start_tx':[readq(10,'start_tx',0xd2),readq(11,None,0xe1,[])],'start_rx':[readq(10,'start_rx',0xd2),readq(11,None,0xe1,[])],'start_status':[readq(10,'start_status',0xd2),readq(11,None,0xe1,[])],'seq_token':[readq(10),readq(11,'token',0xd3,[]),readq(12,None,0xe1,[])]}
for f,e in [('stop_tx',255),('stop_rx',255),('stop_status',0xd3),('stop_busy',255)]:cases[f]=[readq(10),readq(30,f,e,[76]),readq(31,None,0xe1,[])]
if __name__=='__main__':
 out=[]
 for model in (2,517):
  for mode,q in cases.items():
   rec=sequence(model,mode,q);out.append(rec);print(model,mode,[(r['e'],[c['cmd'] for c in r['commands']],r['sticky']) for r in rec['records']],file=sys.stderr)
 print(json.dumps(dict(physical_access=False,fixture_only=True,backend_state_synthetic=True,native_sticky=True,results=out),indent=2))
