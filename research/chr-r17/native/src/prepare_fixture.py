#!/usr/bin/env python3
"""Reuse R16 pinned PFF and fixture makers; emit only metadata patches."""
import hashlib, pathlib, struct, shutil, sys
ROOT=pathlib.Path(__file__).resolve().parent
R16=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else pathlib.Path('/tmp/chr-r16/fs')
BUILD=ROOT.parent/'build'
sys.path.insert(0,str(R16))
import r16_catalogue as r
r.verify_pins()
BUILD.mkdir(exist_ok=True)
txt=BUILD/'txt'
shutil.copytree(R16/'upstream/txt',txt,dirs_exist_ok=True)
for path in [txt/'src/pff.c',txt/'include/pff.h']:
    data=path.read_bytes().replace(b'#pragma bank 255',b'/* fixture build: unbanked */').replace(b' BANKED',b'')
    path.write_bytes(data)
conf=txt/'include/pffconf.h'
raw=conf.read_bytes()
for name in (b'PF_USE_READ',b'PF_USE_LSEEK'):
    import re
    raw,n=re.subn(rb'(#define '+name+rb' +)1',rb'\g<1>0',raw)
    assert n==1
conf.write_bytes(raw)
print('PFF_FIXTURE_CONFIG_SHA256',hashlib.sha256(raw).hexdigest())
(BUILD/'host-shim/gbdk').mkdir(exist_ok=True,parents=True)
(BUILD/'host-shim/gbdk/platform.h').write_text('#define BANKED\n')
lines=['/* generated: synthetic ROM-resident FAT32 directory metadata ONLY */',
       'typedef struct {uint16_t offset;uint8_t value;} Patch;',
       'typedef struct {uint32_t lba; const Patch *patches; uint16_t count;} Sector;',
       'typedef struct {const Sector *sectors;uint32_t cap,fault;uint8_t count;} Case;']
case=[]
for i,(mbr,cycle) in enumerate(((False,False),(True,False),(True,True))):
    cap,s,meta=r.make(32,mbr,cycle)
    gb,gbc,nested,gb_end=meta['dir_ids']
    rows=[r.entry(b'.          ',0x10,gbc,fat32=True),r.entry(b'..         ',0x10,2,fat32=True),r.entry(b'COLOUR  GBC',0x20,46,32768,True)]
    for j in range(1,12):rows.append(r.entry(('ITEM%04dGB '%j).encode(),0x20,46,32768+j,True))
    s[meta['fault_lba']]=r.sector(rows)
    snap,n=r.verify_fixture(cap,s,meta,True,mbr)
    digest=hashlib.sha256(b''.join(struct.pack('<I',k)+v for k,v in snap.items())).hexdigest()
    print('CASE',i,'CAPACITY',cap,'PAIRED_METADATA_SECTORS',n,'SHA256',digest)
    row=[]
    for z,(lba,b) in enumerate(snap.items()):
        name=f'patch_{i}_{z}'
        patches=[f'{{{p},{x}}}' for p,x in enumerate(b) if x]
        lines.append(f'static const Patch {name}[]={{{",".join(patches)}}};')
        row.append(f'{{{lba}UL,{name},{len(patches)}}}')
    lines.append(f'static const Sector case_{i}[]={{{",".join(row)}}};')
    case.append(f'{{case_{i},{cap}UL,{meta["fault_lba"]}UL,{n}}}')
lines.append(f'static const Case cases[]={{{",".join(case)}}};')
(BUILD/'r17_fixture.h').write_text('\n'.join(lines)+'\n')
