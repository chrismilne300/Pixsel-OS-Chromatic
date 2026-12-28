"""One native CPU session with fixture-only R25 driver overlay and fresh synthetic
transactions. The parser and adapter execute natively. No firmware is emitted."""
from pathlib import Path
from collections import Counter
import hashlib,time
def sha(b):return hashlib.sha256(b).hexdigest()
def run_native(rom_path,archive,lib,prior,source,*,case_addr=0xc020,mode_addr=0xc021,finish_addr=0xd000,finish_bytes=b'R27N',fault_plan=lambda *args:None,model=2,max_steps=40000000,extra_receipt=None):
 from cpu_provider import build_fixture
 h,fixture=build_fixture(archive,lib,prior)
 image=Path(rom_path).read_bytes()
 assert len(image)==32768 and image[0x147]==image[0x149]==0
 g=h.init(h.alloc(),model)
 c=h.c;pix=(c.c_uint32*(160*144))();h.pixset(g,pix);h.rgb_set(g,h.rgb)
 rombuf=c.create_string_buffer(image);h.load(g,rombuf,len(image))
 boot=bytearray(256);boot[:4]=bytes.fromhex('F3 C3 FC 00');boot[252:]=bytes.fromhex('3E 01 E0 50')
 bootbuf=c.create_string_buffer(bytes(boot));h.bootload(g,bootbuf,256);h.turbo(g,True,True)
 read=h.fn('GB_read_memory',h.U8,h.P,h.U16);r=h.reg(g).contents
 records=[];errors=[];counts=Counter();blocked_native=[];native_writes=Counter()
 tx=None;minsp=0xffff;start=time.monotonic()
 def u16(a):return read(g,a)|(read(g,a+1)<<8)
 def mem(a,n):return bytes(read(g,a+i) for i in range(n))
 @h.RT
 def rd(_g,a,v):
  if tx:
   if a in fixture:return fixture[a]
   if a==0xbf00:
    cmd=tx['active']
    if not cmd or not cmd['tx']:errors.append(('unexpected status',a,r.pc));return 0
    cmd['status_reads']+=1;cmd['last_status_reads']+=1
    fail=1 if tx['fault']=='cmd_tx_timeout' else 9 if tx['fault']=='cmd_rx_timeout' else 0
    return 0 if fail==len(cmd['tx']) else 0x40
   if a==0xbe00:
    cmd=tx['active']
    if cmd is not None:
     cmd['rx']+=1;packet=bytes(cmd['tx'])
     if cmd['rx']!=1 or len(packet)!=9 or packet[:2]!=b'\xff\x52' or packet[6:]!=b'\xff'*3:
      errors.append(('unexpected packet',packet.hex(),r.pc));return 1
     lba=int.from_bytes(packet[2:6],'big');cmd['wire_lba']=lba
     if tx['fault']=='bad_status':return 1
     try:
      expected=bytes(source(tx['case'],lba))
      if len(expected)!=512:raise ValueError('source length')
     except Exception as exc:
      errors.append(('missing fixture',tx['case'],lba,type(exc).__name__));return 1
     tx['src_lba']=lba;tx['source_sha']=sha(expected)
     payload=expected if tx['fault']!='corrupt_payload' else bytes([expected[0]^1])+expected[1:]
     tx['stream_sha']=sha(payload)
     tx['stream']=b'' if tx['fault']=='token_timeout' else b'\xff\xfe'+payload+b'\xff'
     return 0
    tx['reads']+=1
    n=tx['reads'];return tx['stream'][n-1] if n<=len(tx['stream']) else 0xff
   if a<0x8000 or 0xa000<=a<0xc000:errors.append(('driver unqualified read',a,r.pc));return 0
  elif 0xa000<=a<0xc000:errors.append(('native external read',a,r.pc));return 0
  return v
 @h.WT
 def wr(_g,a,v):
  if tx:
   if 0xc000<=a<0xe000:
    if tx['dest']<=a<tx['dest']+512:tx['written'].append((a,v))
    elif not (0xc001<=a<=0xc005 or tx['sp']-128<=a<tx['sp']):errors.append(('driver unexpected WRAM write',a,r.pc))
    return True
   tx['blocked'].append((a,v))
   if a==0xbe00:
    cmd=tx['active']
    if cmd is None:errors.append(('unsolicited data write',a,r.pc))
    else:cmd['tx'].append(v);cmd['last_status_reads']=0
   if not(a<0x8000 or 0xa000<=a<0xc000):errors.append(('driver unexpected noncart write',a,r.pc))
   return False
  if a<0x8000 or 0xa000<=a<0xc000:
   blocked_native.append((a,v,r.pc));return False
  native_writes['wram' if 0xc000<=a<0xe000 else 'other']+=1
  return True
 try:
  for _ in range(20):
   if r.pc==0x100:break
   h.run(g)
  assert r.pc==0x100
  h.read_cb(g,rd);h.write_cb(g,wr)
  for step in range(1,max_steps+1):
   if r.sp>=0xc000:minsp=min(r.sp,minsp)
   if tx is not None and r.pc==tx['ret']:
    assert tx['active'] is None and r.sp==tx['sp']+2
    cmd=tx['command'];assert cmd
    packet=bytes(cmd['tx']);lba=tx['lba'];dest=tx['dest'];fault=tx['fault']
    expected=b'\xff\x52'+lba.to_bytes(4,'big')+b'\xff'*3
    assert packet==expected[:len(packet)] and cmd['argument']==lba
    e=r.de&255;cur=int.from_bytes(mem(0xc001,4),'little');payload_sha=None
    if e==0:
     assert len(packet)==9 and cmd['wire_lba']==lba and tx['src_lba']==lba
     assert tx['reads']==515 and cur==((lba+1)&0xffffffff)
     assert tx['written']==[(dest+i,b) for i,b in enumerate(tx['stream'][2:514])]
     payload_sha=sha(mem(dest,512));assert payload_sha==tx['stream_sha']
    else:
     assert not tx['written'] and cur==0xffffffff
     if fault in ('cmd_tx_timeout','cmd_rx_timeout'):
      assert e==0xd2 and cmd['last_status_reads']==65536 and not tx['reads']
     elif fault=='token_timeout':assert e==0xd3 and tx['reads']==65537
     elif fault=='bad_status':assert e==0xd2 and not tx['reads']
     else:raise AssertionError(('unplanned failure',e,fault))
    cmd['tx']=packet.hex()
    records.append(dict(case=tx['case'],mode=tx['mode'],lba=lba,fault=fault,dest=f'{dest:04X}',status=e,
     packet=cmd,copy_writes=len(tx['written']),copy_sha256=payload_sha,source_sha256=tx['source_sha'],
     stream_reads=tx['reads'],blocked_writes=len(tx['blocked']),
     blocked_by_address=dict(Counter(f'{a:04X}' for a,v in tx['blocked'])),
     effective_cart_writes=0,stack_balanced=True,cursor=cur))
    tx=None
   if tx is None and r.pc==0x0e5f:
    sp=r.sp;ret=u16(sp);lba=int.from_bytes(mem(sp+2,4),'little');dest=u16(sp+6);count=u16(sp+8)
    assert count==1 and 0xc010<=dest<=0xde00 and dest+512<=sp-128, (hex(sp),hex(dest),count)
    assert 0x1100<=ret<0x8000,('unqualified return',hex(ret))
    assert mem(0xc001,5)==b'\xff'*4+b'\0'
    case=read(g,case_addr);mode=read(g,mode_addr);counts[(case,mode,lba)]+=1
    fault=fault_plan(case,mode,lba,counts[(case,mode,lba)])
    assert fault in (None,'cmd_tx_timeout','cmd_rx_timeout','token_timeout','bad_status','corrupt_payload')
    tx=dict(case=case,mode=mode,lba=lba,dest=dest,sp=sp,ret=ret,fault=fault,active=None,
      command=None,stream=b'',reads=0,written=[],blocked=[],source_sha=None,stream_sha=None,src_lba=None)
   if tx is not None:
    if tx['active'] is not None and r.pc==tx['active']['return_pc']:
     tx['active']['e']=r.de&255;tx['active']['carry']=bool(r.af&0x10);tx['active']=None
    if r.pc==0xb0f:
     assert tx['active'] is None and tx['command'] is None
     command=read(g,r.sp+2);assert command==0x52
     arg=int.from_bytes(mem(r.sp+3,4),'little')
     tx['active']=dict(command=command,argument=arg,return_pc=u16(r.sp),tx=[],rx=0,status_reads=0,last_status_reads=0)
     tx['command']=tx['active']
    assert r.pc in fixture,('driver unknown PC',hex(r.pc),tx['lba'])
   assert not errors,errors[:8]
   if tx is None and (step&255)==0 and mem(finish_addr,len(finish_bytes))==finish_bytes:break
   h.run(g)
  else:raise AssertionError(('instruction budget',hex(r.pc),len(records),mem(finish_addr,len(finish_bytes))))
  assert not errors and tx is None
  return dict(image_sha256=sha(image),model=model,steps=step,elapsed_sec=round(time.monotonic()-start,3),
   mode='native C plus R25 exact CPU overlay and independent simulated transaction resets, not a physical card session',
   min_sp=f'{minsp:04X}',driver_calls=len(records),effective_cart_writes=0,
   blocked_native_cart_writes=blocked_native,native_write_counts=dict(native_writes),physical_access=False,
   receipt={} if extra_receipt is None else extra_receipt(g,read),trials=records)
 finally:h.free(g);h.dealloc(g)
