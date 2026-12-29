"""CHR-R47: offline owner-capture mode entry and release audit. Uses exact
R37 disassembler (copy into prior/) and earlier R43 JSON receipts. Does not
use a device or issue any mapper, debug or SD command."""
from pathlib import Path
import hashlib,json,sys,collections
base=Path(__file__).parent
sys.path.insert(0,str(base/'prior'))
from d_source import dis,r
assert len(r)==32768
assert hashlib.sha256(r).hexdigest()=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
pins={
'd_source.py':'3eb871f70e0e87a61abd2203bdb6ab49a0933f18',
'load_only_receipt.json':'a662cd35de7152ac289fb69b25af982037f682f3',
'entry_replay_receipt.json':'2ba142239be0460f45e4fca3c62ab7d7769addc8',
}
def gitblob(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()
for name,sha in pins.items():
 b=(base/'prior'/name).read_bytes()
 assert gitblob(b)==sha,name
# Extend R37 CFG with inbound direct edges and CALL paths of interest.
roots=[0,0x100,0x216,0x267,0x4c4c,0x5028,0x54f9]
stack=list(roots);seen={};edges=[];out=[];indirect=[]
while stack:
 p=stack.pop()
 if p in seen or not 0<=p<0x7ffe:continue
 l,s=dis(p);op=r[p];seen[p]=(l,s)
 if s=='invalid':raise AssertionError(hex(p))
 if op==0xe9:indirect.append(p);continue
 if op in (0xc9,0xd9):continue
 target=None
 if op in (0xc3,0xcd,0xc2,0xca,0xd2,0xda,0xc4,0xcc,0xd4,0xdc):target=int.from_bytes(r[p+1:p+3],'little')
 elif op in (0x18,0x20,0x28,0x30,0x38):target=(p+2+int.from_bytes(r[p+1:p+2],'little',signed=True))&65535
 elif op in (0xc7,0xcf,0xd7,0xdf,0xe7,0xef,0xf7,0xff):target=op&0x38
 if target is not None:
  edges.append((p,target,op))
  if target>=0x8000:out.append((p,target,op))
  else:stack.append(target)
 if op not in (0xc3,0x18):stack.append(p+l)
assert len(seen)==18665
assert out==[(0x5ce,0xc000,0xc3)]
assert not indirect
targets=[0x100,0x280,0x29a,0x307,0x39d,0x216,0x3a0,0x1017,0x1505,0x14ba,0x54f9,0x240,0x5a7,0x4b34,0x4b78]
inbound={f'{t:04X}':[f'{p:04X}' for p,d,o in sorted(edges) if d==t] for t in targets}
# Warm/cold startup instruction anchors, prelaunch and transition.
for p,s in [(0x100,'jp 0280'),(0x294,'call nz,02ca'),(0x297,'jp 4b34'),(0x4b35,'call 4b78'),(0x4b79,'call 0216'),(0x216,'jp 03a0'),(0x3a2,'ld (bf00),a'),(0x3a7,'ld (bf80),a'),(0x3aa,'ld (0213),a'),(0x4bad,'call 1017'),(0x4bc6,'call 1505'),(0x5504,'call 14ba'),(0x557e,'call 0240'),(0x240,'jp 05a7'),(0x5ce,'jp c000'),(0x5de,'jp 0100'),(0x39d,'jp 0280')]:
 assert dis(p)[1]==s,(hex(p),dis(p))
# Verify the reset result E is not consumed by launch's continuation; its
# first E assignment is an unconditional overwrite on the straight-line path.
after=[]
p=0x5507
while p<=0x550c:
 size,s=dis(p);after.append((p,s));p+=size
assert [s for _,s in after]==['inc sp','ld hl,d97c','ld a,(hl+)','ld e,(hl)']
# Prior native evidence audited, not rerun.
entry=json.loads((base/'prior'/'entry_replay_receipt.json').read_text())
choices=json.loads((base/'prior'/'load_only_receipt.json').read_text())
assert len(entry['results'])==8 and len(choices['results'])==22
assert all(not q['physical_access'] for q in entry['results']+choices['results'])
assert all(q['actual_cartridge_writes']==0 for q in entry['results'])
assert all(q['attempted_external_stores']==0 for q in choices['results'])
assert sum(q['stock_cpu_steps'] for q in entry['results'])==642866
assert sum(q['steps'] for q in choices['results'])==3934
assert {q['stop'] for q in choices['results']}=={'handoff','erase','return'}
print(json.dumps(dict(scope='new exact owner capture static CFG plus old native receipt audit; no hardware',capture_sha256=hashlib.sha256(r).hexdigest(),instruction_starts=len(seen),inbound_direct_edges=inbound,external_direct_transfers=[[hex(x),hex(y),hex(o)] for x,y,o in out],indirect_jp=indirect,launch_continuation_after_reset_return=[(hex(p),s) for p,s in after],old_native_entry_cases=8,old_native_choice_cases=22,old_cpu_steps=646800,physical_access=False),indent=2))
