"""Static reachability inventory of an owner-supplied Kaico capture; no device I/O."""
from pathlib import Path
import hashlib, sys, json, collections
from d_source import dis,r
assert hashlib.sha256(r).hexdigest()=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
# Recursive traversal of direct transfers only. Calls conservatively return;
# arbitrary memory, actual mapper state, stack target corruption are not modeled.
roots=[0,0x100,0x216,0x267,0x4c4c,0x5028,0x54f9]
stack=list(roots); seen={}; out=[]; jphl=[]; invalid=[]; halt=[]; overlaps=[]
csr=[]
while stack:
 p=stack.pop()
 if p in seen:continue
 if not(0<=p<0x7ffe):continue
 l,s=dis(p);op=r[p]; seen[p]=(l,s)
 if s=='invalid':invalid.append(p);continue
 if op==0xe9:jphl.append(p);continue
 if op in (0xc9,0xd9):continue
 if op in (0x10,0x76):halt.append(p);stack.append(p+l);continue
 if op in (0xc3,0xcd,0xc2,0xca,0xd2,0xda,0xc4,0xcc,0xd4,0xdc):
  target=int.from_bytes(r[p+1:p+3],'little'); csr.append((p,target,op))
  if target>=0x8000:out.append((p,target,op))
  else:stack.append(target)
  if op!=0xc3:stack.append(p+l)
  continue
 if op in (0x18,0x20,0x28,0x30,0x38):
  target=(p+2+int.from_bytes(r[p+1:p+2],'little',signed=True))&65535
  if target>=0x8000:out.append((p,target,op))
  else:stack.append(target)
  if op!=0x18:stack.append(p+l)
  continue
 if op in (0xc7,0xcf,0xd7,0xdf,0xe7,0xef,0xf7,0xff):stack.append(op&0x38)
 # JP HL is handled, conditional RET is conservatively fallthrough.
 stack.append(p+l)
for p,(l,s) in seen.items():
 if any(t in seen for t in range(p+1,p+l)):overlaps.append(p)
# Key static transfer anchors from independently-reviewed exact instructions.
assert (0x5ce,0xc000,0xc3) in out
assert not jphl
print(json.dumps(dict(scope='direct CFG only: no model of dynamic stack/memory modification',roots=[hex(i) for i in roots],capture_sha256=hashlib.sha256(r).hexdigest(),instruction_starts=len(seen),direct_out_of_rom_transfers=[(hex(p),hex(t),hex(o)) for p,t,o in out],jp_hl=[hex(p) for p in jphl],invalid=[hex(p) for p in invalid],overlap=[hex(p) for p in overlaps],halt_stop=[hex(p) for p in halt],raw_e9_byte_locations=[hex(i) for i,x in enumerate(r) if x==0xe9],physical_access=False),indent=2))
