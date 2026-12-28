"""Extend common R25 placement with actual fast read and caller guards.
python compose_extended.py OWNER.zip libsameboy.so PRIOR_ROOT GUARD_DIR ALT_DIR
"""
from pathlib import Path
import sys,hashlib
guarddir,altdir=map(Path,sys.argv[4:6])
compose_file=Path(__file__).with_name('compose.py')
exec(compile(compose_file.read_text().split('# Reuse original tests and assertions')[0],str(compose_file),'exec'))
def exact(path,pin):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==pin;return b.decode()
guard_src=exact(guarddir/'guard_replay.py','f71d4f9bdd7e5262d23c5e1e524446f240e17d7e7cf6f8324662848f0627232c')
fast_src=exact(altdir/'fast_command_replay.py','0df04c7cc4a6ea65bc900022e182e37c662b2abbac709f72f878086711ec2ced')
call_src=exact(altdir/'composed_caller_replay.py','a75c5d78a3d308b88b86f380cceac92649505cb06e56815c7dc15eb46e60ac6b')
sys.argv[4]=str(root/'chr-r24/sd');sys.path.insert(0,sys.argv[4])
ns={'__name__':'r25_guard_builder'};exec(guard_src.split('def trial',1)[0],ns)
guard=ns['guard'];old_starts=[0x7100,0x7120,0x7140,0x7150,0x7170,0x7190]
start=cursor;layout={}
for old in old_starts:
 size=0
 while old+size in guard:size+=1
 assert size
 layout[old]=(cursor,size);cursor+=size
assert cursor-start==101 and cursor<=0x0b0f
new=guard_src
for old,(pos,size) in layout.items():new=new.replace(hex(old),hex(pos))
new=new.replace(f'k>={hex(layout[0x7100][0])}',f'{hex(start)}<=k<{hex(cursor)}')
ns={'__name__':'r25_guard_relocated'};exec(new.split('def trial',1)[0],ns)
merged_guards=ns['guard']
assert len([k for k in merged_guards if start<=k<cursor])==101
composed.update((k,v) for k,v in merged_guards.items() if start<=k<cursor)
sys.path.insert(0,str(altdir));import fast_command_replay as fast
assert len(fast.tail)==104
composed.update((0x0b0f+i,v) for i,v in enumerate(fast.tail))
capture('guard_pairs',new,{'__name__':'__main__'})
s=call_src
for old,name in [('CD B0 70','caller_stop'),('CD C0 70','caller_failure')]:
 s=rep(s,old,ins(0xcd,name).hex(' '))
for old,name in [('0x70b0','caller_stop'),('0x70c0','caller_failure')]:s=rep(s,old,hex(addr(name)))
s=rep(s,'CD A0 70 C8 E1 C1 C3 1B 0F',(ins(0xcd,'stop')+H('C8 E1 C1 C3 1B 0F')).hex(' '))
capture('actual_fast_caller',s,{'__name__':'__main__'})
assert len(results['guard_pairs']['trials'])==98 and len(results['actual_fast_caller']['trials'])==12
print(json.dumps(dict(shared_layout={k:[f'{v[0]:04X}',v[1]] for k,v in regions.items()},guard_layout={f'{k:04X}':[f'{v[0]:04X}',v[1]] for k,v in layout.items()},shared_and_guard_bytes=cursor-0x09f1,remaining_first_range=0x0b0f-cursor,fast_bytes=104,remaining_fast_range=0x0bd2-0x0b0f-104,fixture_only=True,hardware_access=False,physical_mapping_verified=False,full_init_verified=False,crc_transport_not_bound=True,results=results),indent=2))
