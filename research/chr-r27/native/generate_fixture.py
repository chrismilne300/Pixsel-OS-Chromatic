"""R27 native fixture reference and external transport data. Reuse R26 makers exactly."""
import sys, json, struct, hashlib
from pathlib import Path
r26=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(r26));from fixture import make_fixture
lines=['/* generated synthetic metadata only */', 'typedef struct {uint16_t offset;uint8_t value;} Patch;', 'typedef struct {uint32_t lba; const Patch *patches; uint16_t count;} Sector;', 'typedef struct {const Sector *sectors;uint32_t cap,fault;uint8_t count;} Case;']
cases=[];fixture=[]
for i in range(4):
 cap,sectors,meta=make_fixture(i if i<3 else 0)
 if i==3:
  sectors=dict(sectors); lba=meta['fault_lba']; b=bytearray(sectors[lba])
  assert b[64:75]==b'COLOUR  GBC'; b[64:75]=b'MILO    GBC';struct.pack_into('<I',b,64+28,262144)
  assert b[96:107]==b'ITEM0001GB '; b[96:107]=b'POCKET  GB '
  assert b[416:427]==b'ITEM0011GB '; b[416:427]=b'PIXSEL  GB '
  sectors[lba]=bytes(b)
 entries=[]
 for j,(lba,d) in enumerate(sorted(sectors.items())):
  n=f'patch_{i}_{j}'; patch=','.join(f'{{{k},{v}}}' for k,v in enumerate(d) if v)
  lines.append(f'static const Patch {n}[]={{{patch or "{0,0}"}}};'); entries.append(f'{{{lba}UL,{n},{sum(bool(x) for x in d)}}}')
 lines.append(f'static const Sector case_{i}[]={{{",".join(entries)}}};')
 cases.append(f'{{case_{i},{cap}UL,{meta["fault_lba"]}UL,{len(entries)}}}')
 fixture.append(dict(capacity=cap,fault_lba=meta['fault_lba'],sector_sha256={str(k):hashlib.sha256(v).hexdigest() for k,v in sorted(sectors.items())},sectors={str(k):v.hex() for k,v in sorted(sectors.items())}))
lines.append(f'static const Case cases[]={{{",".join(cases)}}};')
(out/'r27_fixture.h').write_text('\n'.join(lines)+'\n')
(out/'fixture.json').write_text(json.dumps(fixture,separators=(',',':'))+'\n')
