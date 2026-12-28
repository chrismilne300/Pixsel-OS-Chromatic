"""R25 combined placement and prior fixture regression; no image/hardware.
python compose.py OWNER.zip libsameboy.so STAGED_PRIOR_ROOT
"""
import sys,hashlib,json,io,contextlib
from pathlib import Path
root=Path(sys.argv[3]).resolve()
pins={
'chr-r22/timeout/r22_repair_replay.py':'a741dd9311c7b716185da7f07d51178b31971a12f69197ee398e028123f51227',
'chr-r22/timeout/token_helper_replay.py':'8a90cde2e0a7b21da3b103f7b5c8fb5427bb5629e986f7cc62127cf76d546879',
'chr-r23/storage/compact_replay.py':'3049a106f95055889dca108d113480c88f0d00611e60c507eb5833f07a7d1d3b',
'chr-r23/status/caller_replay.py':'90b59e8a079dae3b0c2619818cb6333c2ea424e87a3c6b41a66359321b67b340',
'chr-r23/status/init_replay.py':'79614be095bb48d128bb3b8bb07ca53af7bbfb55577e1b6cb084c9e2be2b1c61',
'chr-r24/sd/full_command_replay.py':'496ba523354e87e1ffefe01438e831a616ab1f775ba32411de362aa455856f1d',
'chr-r22/sector/native_crc.py':'a93bf28e1773ac13f16a1fbe7d7febe136752436a7cfc6463562b35d0cfcdcbe'}
def read(path):
 b=(root/path).read_bytes()
 if path in pins:assert hashlib.sha256(b).hexdigest()==pins[path],path
 return b.decode()
for path in pins:read(path)
sys.argv[3]=str(root/'chr-r22/timeout');sys.path.insert(0,sys.argv[3])
import r22_repair_replay as r
sys.path.insert(0,str(root/'chr-r22/sector'))
from native_crc import make_crc_checker
H=bytes.fromhex
s=read('chr-r23/storage/compact_replay.py');ns={'r':r}
exec(s[s.index('def H('):s.index('r.code,regions,crc_start=patch()')],ns)
composed,oldregs,oldcrc=ns['patch']()
for pos,blob in oldregs.values():
 for i in range(len(blob)):del composed[pos+i]
src=read('chr-r24/sd/full_command_replay.py');ns={'__name__':'r25_command_builder'}
exec(src.split('if __name__',1)[0],ns)
command=ns['tail'];assert len(command)==124
regions={};cursor=0x09f1
def place(name,blob):
 global cursor
 assert cursor+len(blob)<=0x0b0f
 regions[name]=(cursor,len(blob))
 composed.update((cursor+i,b) for i,b in enumerate(blob))
 cursor+=len(blob)
def addr(name):return regions[name][0]
def ins(op,name):return bytes([op])+addr(name).to_bytes(2,'little')
for name,(unused,blob) in oldregs.items():place(name,blob)
for site,name,op in [(0x436,'guard',0xcd),(0x43f,'token',0xcd),(0x3f5,'ready',0xc3),(0x3b7,'tail',0xc3)]:
 composed.update((site+i,b) for i,b in enumerate(ins(op,name)))
place('caller_stop',ins(0xcd,'stop')+H('C8 E1 C1 C3 1B 0F'))
place('caller_failure',H('CD 25 02 C3 09 10'))
place('init_stop',ins(0xcd,'stop')+H('C8 21 05 C0 36 00 E1 C3 1F 0E'))
place('init_clock',H('33 C1 DA 1F 0E 03 C3 13 0C'))
place('crc',make_crc_checker())
composed.update((0x0975+i,b) for i,b in enumerate(command))
assert cursor-0x09f1==146 and not any(x in composed for x in range(cursor,0x0b0f))
r.code=composed
results={}
def capture(name,source,namespace):
 buf=io.StringIO()
 with contextlib.redirect_stdout(buf):exec(compile(source,name,'exec'),namespace)
 results[name]=json.JSONDecoder().raw_decode(buf.getvalue().lstrip())[0]
 print(name,len(results[name]['trials']),file=sys.stderr)
def rep(s,old,new):
 assert s.count(old)==1,(old,s.count(old))
 return s.replace(old,new)
# Reuse original tests and assertions; only fixture addresses changed.
s=read('chr-r22/timeout/r22_repair_replay.py').split("if __name__=='__main__':",1)[1]
s=rep(s,'0x70a0',hex(addr('stop')))
capture('lower','if True:'+s,r.__dict__)
s=read('chr-r23/status/caller_replay.py')
for old,name in [('CD B0 70','caller_stop'),('CD C0 70','caller_failure')]:
 s=rep(s,old,ins(0xcd,name).hex(' '))
for old,name in [('0x70b0','caller_stop'),('0x70c0','caller_failure')]:s=rep(s,old,hex(addr(name)))
s=rep(s,'CD A0 70 C8 E1 C1 C3 1B 0F',(ins(0xcd,'stop')+H('C8 E1 C1 C3 1B 0F')).hex(' '))
s=rep(s,'for fixed in [False,True]:','for fixed in [True]:')
capture('caller',s,{'__name__':'__main__'})
s=read('chr-r23/status/init_replay.py')
s=rep(s,'CD D0 70',ins(0xcd,'init_stop').hex(' '));s=rep(s,'C3 E0 70',ins(0xc3,'init_clock').hex(' '))
s=rep(s,'0x70d0',hex(addr('init_stop')));s=rep(s,'0x70e0',hex(addr('init_clock')))
s=rep(s,'CD A0 70 C8 21 05 C0 36 00 E1 C3 1F 0E',(ins(0xcd,'stop')+H('C8 21 05 C0 36 00 E1 C3 1F 0E')).hex(' '))
s=rep(s,'for fixed in (False,True):','for fixed in (True,):')
capture('early_init',s,{'__name__':'__main__'})
s=read('chr-r24/sd/full_command_replay.py')
line='fixture.update((0x0975+i,v) for i,v in enumerate(tail))'
s=rep(s,line,line+'\n        fixture.update((a,v) for a,v in code.items() if 0x09f1<=a<0x0b0f)')
s=rep(s,'for fixed in (False,True):','for fixed in (True,):')
capture('command',s,{'__name__':'__main__'})
s=read('chr-r22/sector/test_native_crc.py')
s=rep(s,'image=bytearray(32768);image[0x4000:0x4000+len(checker)]=checker','image=bytearray(32768);\n for a_,v in merged.items():image[a_]=v')
s=s.replace('0x4000',hex(addr('crc')))
capture('crc',s,{'__name__':'__main__','__file__':str(root/'chr-r22/sector/test_native_crc.py'),'merged':composed})
assert [len(results[k]['trials']) for k in ('lower','caller','early_init','command','crc')]==[21,9,5,18,12]
print(json.dumps(dict(layout={k:{'start':f'{pos:04X}','bytes':size} for k,(pos,size) in regions.items()},compact_command_bytes=len(command),reclaimed=286,used=cursor-0x09f1,remaining=0x0b0f-cursor,fixture_only=True,hardware_access=False,physical_mapping_verified=False,full_init_verified=False,command_0B0F_stubbed_in_caller=True,crc_transport_not_bound=True,results=results),indent=2))
