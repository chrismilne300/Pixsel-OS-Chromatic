"""CPU overlay of R29 only while fixture gate runs, never a deployable ROM."""
from pathlib import Path
import ctypes as c,collections,hashlib,json,sys
sys.path.insert(0,'/tmp/r29-build')
from lifecycle import patch,rom,RT,WT,reg,read,rdset,wrset
code=((0x219,0x22e),(0x3ae,0x453),(0xf54,0x1017),(0x1246,0x1343),(0x1401,0x143c))
def allowed(a):return a in patch or any(lo<=a<hi for lo,hi in code)
def sha(b):return hashlib.sha256(b).hexdigest()
def install(g,fixture,negative=False):
 program=Path("R30-FIXTURE-DO-NOT-INSTALL.gb").read_bytes()
 gates={a:program.index(bytes((0xcd,a&255,a>>8)),0x1200,0x7200)+3 for a in (0x7200,0x7220)}
 assert len(set(gates.values()))==2
 r=reg(g).contents
 sectors={int(k):bytes.fromhex(v) for k,v in fixture['sectors'].items()}
 state='idle';next_lba=None;s213=rom[0x213];tx=None;active=None
 errors=[];records=[];writes=collections.Counter();dmas=collections.Counter();min_sp=0xffff
 def mem(a,n):return bytes(read(g,i) for i in range(a,a+n))
 def u16(a):return int.from_bytes(mem(a,2),'little')
 @RT
 def rd(_g,a,v):
  nonlocal tx,active,state,next_lba,min_sp
  if tx is None:
   if a not in (0x7200,0x7220):return v
   sp=r.sp;ret=u16(sp);lba=int.from_bytes(mem(sp+2,4),'little');dst=u16(sp+6);count=u16(sp+8);kind='read' if a==0x7200 else 'close'
   # Exact entry through the C ABI only. Reject foreign gate callers.
   if ret!=gates[a] or (kind=='read' and not (0xc200<=dst<=0xc9af-512 and count==1)):
    errors.append(('gate ABI',hex(ret),hex(dst),count));return 0x76
   tx=dict(kind=kind,ret=ret,sp=sp,lba=lba,dst=dst,commands=[],nread=0,written=[],source=None,blocked=0,post_ready=0,initial_state=state)
  if a==tx['ret']:
   if active is not None:errors.append(('active command at return',active))
   e=r.de&255;cur=int.from_bytes(mem(0xc125,4),'little')
   kind=tx['kind'];dst=tx['dst'];lba=tx['lba']
   if r.sp!=tx['sp']+2:errors.append(('unbalanced',r.sp,tx['sp']))
   if e==0 and kind=='read':
    exp=sectors.get(lba)
    if not exp or state!='reading' or cur!=next_lba or cur!=lba+1 or tx['source']!=lba or tx['nread']!=515 or tx['written']!=[(dst+i,x) for i,x in enumerate(exp)]:
     errors.append(('read verify',lba,e,cur,next_lba,state,tx['nread'],len(tx['written'])))
   elif tx['written']:errors.append(('failed/close wrote data',len(tx['written'])))
   if kind=='close' and e==0 and (state!='idle' or cur!=0xffffffff):errors.append(('close verify',state,cur))
   for cmd in tx['commands']:cmd['wire']=bytes(cmd['wire']).hex()
   records.append(dict(kind=kind,lba=lba if kind=='read' else None,e=e,cursor=cur,copy_writes=len(tx['written']),nread=tx['nread'],blocked=tx['blocked'],commands=tx['commands'],initial_state=tx['initial_state'],final_state=state))
   tx=None;return v
  min_sp=min(min_sp,r.sp)
  if active is not None and a==active['ret']:
   active['status']=r.de&255;active=None
  if a==0xf54:
   if active is not None:errors.append(('nested command',))
   cmd=read(g,r.sp+2);arg=int.from_bytes(mem(r.sp+3,4),'little');active=dict(cmd=cmd,arg=arg,ret=u16(r.sp),wire=[],rx=0,ready=0);tx['commands'].append(active)
  if a==0x203:return 1
  if a==0x213:return s213
  if a in patch:return patch[a]
  if allowed(a):return rom[a]
  if a==0xbf00:
   if active is not None:active['ready']+=1;return 0x40
   if state=='stop_pending':
    tx['post_ready']+=1
    if tx['post_ready']<3:return 0
    state='idle';next_lba=None;return 0x40
   errors.append(('unexpected readiness',state,hex(r.pc)));return 0
  if a==0xbe00:
   if active is not None:
    active['rx']+=1;p=bytes(active['wire']);expected=b'\xff'+bytes([active['cmd']])+active['arg'].to_bytes(4,'big')+b'\xff'*3
    if p!=expected or active['rx']!=1:errors.append(('packet',p.hex(),expected.hex()));return 1
    if active['cmd']==82 and state=='idle':
     if negative:return 1
     state='reading';next_lba=active['arg'];return 0
    if active['cmd']==76 and state=='reading':state='stop_pending';return 0
    errors.append(('bad command/state',active['cmd'],state));return 1
   if state!='reading':errors.append(('data out of read',state));return 255
   tx['nread']+=1
   if tx['nread']==1:
    tx['source']=next_lba
    if next_lba not in sectors:errors.append(('outside fixture allowlist',next_lba));return 255
    tx['stream']=b'\xff\xfe'+sectors[next_lba]+b'\xff'
   n=tx['nread'];stream=tx.get('stream',b'');v=stream[n-1] if n<=len(stream) else 255
   if n==515:next_lba+=1
   return v
  if a<0x8000 or 0xa000<=a<0xc000:
   errors.append(('unapproved read',hex(a),hex(r.pc)));return 0
  return v
 @WT
 def wr(_g,a,v):
  nonlocal s213
  writes[a]+=1
  if a==0xff46:dmas[v]+=1
  if tx is None:
   if a<0x8000 or 0xa000<=a<0xc000 or a in (0xff01,0xff02):errors.append(('outside gate write',hex(a),v));return False
   return True
  if 0xc000<=a<0xe000:
   dst=tx['dst'];sp=tx['sp']
   if tx['kind']=='read' and dst<=a<dst+512:tx['written'].append((a,v))
   elif not(0xc125<=a<=0xc129 or 0xc1f0<=a<=0xc1f2 or sp-128<=a<=sp+10):errors.append(('escaped WRAM',hex(a),hex(r.pc)))
   return True
  if a<0x8000 or 0xa000<=a<0xc000:
   tx['blocked']+=1
   if a==0x213:s213=v
   elif a==0xbe00:
    if active is None:errors.append(('unsolicited tx',hex(r.pc)))
    else:active['wire'].append(v)
   elif a not in (0xbf00,0xbf80):errors.append(('unapproved write',hex(a),hex(r.pc)))
   return False
  errors.append(('unexpected gate I/O write',hex(a),hex(r.pc)));return False
 rdset(g,rd);wrset(g,wr)
 def audit():
  assert not errors,errors[:10]
  assert tx is None and active is None and state=='idle',(tx,active,state)
  assert records
  if negative:
   assert records[0]['e']==0xd2 and all(x['e']==0xe1 and x['blocked']==0 for x in records[1:]),records
  else:assert all(x['e']==0 for x in records),records[-5:]
  return dict(records=records,counts=dict(collections.Counter(x['kind'] for x in records)),command_counts=dict(collections.Counter(q['cmd'] for x in records for q in x['commands'])),effective_cart_writes=0,blocked_simulated_cart_writes=sum(x['blocked'] for x in records),min_native_sp=min_sp,dmas=dict(dmas),final_state=state)
 return rd,wr,audit,errors,writes,dmas
