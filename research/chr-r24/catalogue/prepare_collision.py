"""Append synthetic collision fixture without altering R17/R16 parser."""
from pathlib import Path
import sys,struct,hashlib
r16=Path(sys.argv[1]); build=Path(sys.argv[2])
sys.path.insert(0,str(r16));import r16_catalogue as r
sys.path.insert(0,str(Path(__file__).parent));from pxm1 import pack,HEADER,RECORD
r.verify_pins()
cap,s,meta=r.make(32,True)
gb,gbc,nested,gb_end=meta['dir_ids']
def e(n,a,c,z=0):return r.entry(n,a,c,z,True)
def lfn(name,alias):
    # One real FAT LFN slot <=13 UTF16 chars; ignored by exact PFF/R17.
    assert len(name.encode('utf-16le'))<=26
    c=0
    for b in alias:c=((c>>1)|((c&1)<<7));c=(c+b)&255
    row=bytearray(32)
    row[0]=0x41;row[11]=0xf;row[13]=c
    units=name.encode('utf-16le')+b'\x00\x00'
    units=(units+b'\xff\xff'*13)[:26]
    row[1:11]=units[:10];row[14:26]=units[10:22];row[28:32]=units[22:]
    return bytes(row)
def d(cl):return meta['data']+cl-2
# Same alias under a different parent, same base differing extension, distinct aliases with similar long names.
a=b'LONGNA~1GBC';b=b'LONGNA~2GBC'
s[d(gb_end)]=r.sector([e(b'DEMO    GB ',0x20,44,32768),e(b'DEMO    GBC',0x20,45,32768),
                     lfn("Long Name A",a),e(a,0x20,46,65536),
                     lfn("Long Name B",b),e(b,0x20,47,65536),
                     e(b'PXTITLESPXM',0x20,46,208)])
s[d(gbc)]=r.sector([e(b'.          ',0x10,gbc),e(b'..         ',0x10,2),
                   lfn("Long Name C",a),e(a,0x20,46,65536)])
snap,n=r.verify_fixture(cap,s,meta,True,True)
lines=[];spec=[]
for z,(lba,raw) in enumerate(snap.items()):
    name=f'patch_collision_{z}';patches=[f'{{{i},{x}}}' for i,x in enumerate(raw) if x]
    lines.append(f'static const Patch {name}[]={{{",".join(patches)}}};')
    spec.append(f'{{{lba}UL,{name},{len(patches)}}}')
lines.append(f'static const Sector collision_case[]={{{",".join(spec)}}};')
# Second malformed metadata fixture: duplicate SFN on second page.
s[d(gb_end)]=r.sector([e(b'DEMO    GB ',0x20,44,32768),e(b'DEMO    GBC',0x20,45,32768),
                     lfn("Long Name A",a),e(a,0x20,46,65536),
                     lfn("Long Name B",b),e(b,0x20,47,65536),
                     e(b'EXTRA1  GB ',0x20,45,32768),e(b'EXTRA2  GB ',0x20,45,32768),
                     e(a,0x20,45,65536)])
dup,n2=r.verify_fixture(cap,s,meta,True,True)
spec2=[]
for z,(lba,raw) in enumerate(dup.items()):
    name=f'patch_dup_{z}';patches=[f'{{{i},{x}}}' for i,x in enumerate(raw) if x]
    lines.append(f'static const Patch {name}[]={{{",".join(patches)}}};')
    spec2.append(f'{{{lba}UL,{name},{len(patches)}}}')
lines.append(f'static const Sector dup_case[]={{{",".join(spec2)}}};')
path=build/'r17_fixture.h';orig=path.read_text();needle='static const Case cases[]';assert orig.count(needle)==1
before,after=orig.split(needle)
orig=before+"\n".join(lines)+"\n"+needle+after
idx=orig.rindex('};')
orig=orig[:idx]+f',{{collision_case,{cap}UL,{meta["fault_lba"]}UL,{n}}},{{dup_case,{cap}UL,{meta["fault_lba"]}UL,{n2}}}'+orig[idx:]
path.write_text(orig)
rows=[("DEMO.GB",32768,"SAME BASE GB"),("DEMO.GBC",32768,"SAME BASE GBC"),("LONGNA~1.GBC",65536,"LONG ONE"),("LONGNA~2.GBC",65536,"LONG TWO")]
normal=pack(rows); other=pack([("LONGNA~1.GBC",65536,"OTHER PARENT")])
from zlib import crc32
def forged(records):
    return HEADER.pack(b"PXM1",1,48,len(records)//48,len(records),crc32(records))+records
parts=[normal[i:i+48] for i in range(16,len(normal),48)]
cases={"good":normal,"other":other,"empty":pack([]),
       "wrong_size":pack([("DEMO.GB",99999,"SIZE MISMATCH")]),
       "bad_crc":normal[:-1]+bytes([normal[-1]^1]),
       "duplicate":forged(parts[0]+parts[0]),
       "out_of_order":forged(parts[1]+parts[0]),
       "bad_alias":forged(b' '+parts[0][1:]),
       "bad_title":forged(parts[0][:16]+b'\\'+parts[0][17:]),
       "bad_padding":forged(parts[0][:-1]+b'!'),
       "max_title":pack([("DEMO.GB",32768,"ABCDEFGHIJKLMNOPQRSTUVWXYZ123456")]),
       "max_count":pack([(f"ITEM{i:04}.GB",32768,f"ITEM {i}") for i in range(256)])}
lines=[]
for name,data in cases.items():lines.append(f'static const uint8_t {name}[] = {{{",".join(str(x) for x in data)}}};')
(build/'r24_manifest_cases.h').write_text("\n".join(lines)+"\n")
print("COLLISION_FIXTURE_SHA256",hashlib.sha256(b"".join(struct.pack("<I",k)+v for k,v in snap.items())).hexdigest(),"metadata_sectors",n)
