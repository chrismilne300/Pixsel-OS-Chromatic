"""Reuse R27 fixture and R20 independent chain oracle; emit malformed synthetic metadata."""
import sys,json,struct,hashlib,runpy
from pathlib import Path
r26, r27, r20, out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
sys.argv=[str(r27/'generate_fixture.py'),str(r26),str(out)]
runpy.run_path(sys.argv[0],run_name='__main__')
seed=json.loads((out/'fixture.json').read_text())
from fixture import make_fixture
sys.argv=[str(r20/'metadata.py'),str(r26/'chr-r16/fs')]
sys.path.insert(0,str(r20)); from metadata import plan,alter,FixtureMedia,ReadFault
cases=[]; oracles=[]; patch_cache={}; lines=[
 '/* synthetic metadata only, from pinned R27 fixtures and R20 oracle */',
 'typedef struct {uint16_t offset;uint8_t value;} Patch;',
 'typedef struct {uint32_t lba;const Patch *patches;uint16_t count;} Sector;',
 'typedef struct {const Sector *sectors;uint32_t cap,fault;uint8_t count,kind;uint32_t roots[4];} Case;']
for i in range(10):
 src=i if i<4 else 1
 row=seed[src]
 cap=row['capacity'];s={int(k):bytes.fromhex(v) for k,v in row['sectors'].items()}
 _,_,m=make_fixture(src if src<3 else 0)
 gb,gbc,nested,_=m['dir_ids']; roots=[2,gb,gbc,nested]
 kind=1 if src in (0,3) else 2
 if i==4:alter(s,2048,11,b'\x00\x10') # BPB 4096 bytes/sector
 if i==5:alter(s,m['fat2'],12,b'\x00') # first mirror mismatch
 if i==6:
  for lba in (m['fat1'],m['fat2']):alter(s,lba,16,struct.pack('<I',4)) # GBC post-end cycle
 if i in (7,8):
  old=m['fault_lba'];new=m['data']+126
  alter(s,m['root'],9*32+26,struct.pack('<H',128))
  alter(s,old,26,struct.pack('<H',128));s[new]=s.pop(old)
  s[m['fat1']+1]=s[m['fat2']+1]=struct.pack('<I',0xfffffff)+bytes(508)
  roots[2]=128
  if i==8:s[m['fat2']+1]=bytes(512)
 if i==9:
  for lba in (m['fat1'],m['fat2']):alter(s,lba,16,struct.pack('<I',0))
 try:
  rows,lbas,pairs=plan(FixtureMedia(cap,s),'mbr' if kind==2 else 'superfloppy')
  assert set(lbas)==set(s),(i,lbas,sorted(s))
  assert i in (0,1,3,7),i
  oracle=dict(accepted=True,entries=len(rows),read_pairs=pairs,lbas=lbas)
 except ReadFault as e:
  assert i not in (0,1,3,7),(i,str(e))
  oracle=dict(accepted=False,reason=str(e))
 oracles.append(dict(case=i,**oracle))
 entries=[]
 for j,(lba,d) in enumerate(sorted(s.items())):
  n=patch_cache.get(d)
  if n is None:
   n=f'patch_{i}_{j}';patch=','.join(f'{{{k},{v}}}' for k,v in enumerate(d) if v)
   lines.append(f'static const Patch {n}[]={{{patch or "{0,0}"}}};')
   patch_cache[d]=n
  entries.append(f'{{{lba}UL,{n},{sum(bool(x) for x in d)}}}')
 lines.append(f'static const Sector case_{i}[]={{{",".join(entries)}}};')
 cases.append(f'{{case_{i},{cap}UL,{m["fault_lba"]}UL,{len(entries)},{kind},{{'+','.join(f'{x}UL' for x in roots)+'}}')
 seedrow=dict(capacity=cap,fault_lba=m['fault_lba'],sector_sha256={str(k):hashlib.sha256(v).hexdigest() for k,v in sorted(s.items())},sectors={str(k):v.hex() for k,v in sorted(s.items())},roots=roots,kind=kind)
 seed[i:i+1]=[seedrow] if i>=4 else [seed[i]] # append modified cases only
lines.append(f'static const Case cases[]={{{",".join(cases)}}};')
(out/'r28_fixture.h').write_text('\n'.join(lines)+'\n')
(out/'fixture.json').write_text(json.dumps(seed,separators=(',',':'))+'\n')
(out/'oracle.json').write_text(json.dumps(oracles,indent=2)+'\n')
