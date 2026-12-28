"""R17P CRC differences; offline analysis of exact archived reference.
No device or cart bus access, no firmware code execution.
"""
from pathlib import Path
import zipfile,zlib,hashlib,json,sys
p=Path(sys.argv[1])
assert hashlib.sha256(p.read_bytes()).hexdigest()=="c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455"
target=0x597D9828
assert hashlib.sha256(p.read_bytes()).hexdigest()=='c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455'
with zipfile.ZipFile(p) as z: rom=z.read('EDGB/GBOS.GB')
assert hashlib.sha256(rom).hexdigest()=='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
assert hashlib.sha256(rom).hexdigest()=='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
buf=rom[0x05c6:0x06c6]; a=bytearray(buf)
base=zlib.crc32(buf); dtarget=target^base
diffs={}; hits=[]; cases=0
for i in range(16,256):
    orig=buf[i]
    for v in range(256):
        if v==orig:continue
        a[i]=v;c=zlib.crc32(a);d=c^base;cases+=1
        if c==target:hits.append((i,v))
        diffs.setdefault(d,[]).append((i,v))
    a[i]=orig
pair=set()
for d,vs in diffs.items():
    for i,v in vs:
        for j,w in diffs.get(d^dtarget,[]):
            if i<j:pair.add((i,v,j,w))
# Contiguous all-constant overwritten region, any offset >=16.
# Precompute per-position XOR changes from baseline, which are linear.
single={(i,v):d for d,vs in diffs.items() for i,v in vs}
const_hits=[]; const_cases=0
for val in range(256):
    for start in range(16,256):
        accum=0
        for end in range(start,256):
            accum ^= single.get((end,val),0)
            const_cases+=1
            if accum==dtarget:const_hits.append((start,end+1,val))
# Check replacing a complete suffix from nearby ROM segments.
# Exclude first matching 16 and allow arbitrary suffix length >=8.
# Candidate window starts anywhere in archive; no execution.
suffix_hits=[]; suffix_cases=0
for k in range(16,249):
    n=256-k; prefix=zlib.crc32(buf[:k])
    for pos in range(len(rom)-n+1):
        c=zlib.crc32(rom[pos:pos+n],prefix);suffix_cases+=1
        if c==target:suffix_hits.append((k,pos,n))
assert hits==[(20,234)]
assert len(pair)==1
assert const_hits==[(20,21,234)]
assert suffix_hits==[]
m=bytearray(buf); m[20]=234
receipt=dict(archive_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),vendor_rom_sha256=hashlib.sha256(rom).hexdigest(),one_byte_original=f'{buf[20]:02X}',one_byte_hypothesis=f'{m[20]:02X}',one_byte_hypothesis_offset_hex='14',original_second_block_crc32=f'{zlib.crc32(buf[16:32]):08X}',hypothetical_second_block_crc32=f'{zlib.crc32(m[16:32]):08X}',original_tail_after_C014_crc32=f'{zlib.crc32(buf[21:]):08X}',reference_sha256=hashlib.sha256(buf).hexdigest(),target=f'{target:08X}',reference_crc32=f'{base:08X}',reference_prefix16=f'{zlib.crc32(buf[:16]):08X}',single_byte_candidates=cases,single_byte_hits=hits,two_arbitrary_byte_hits=len(pair),constant_contiguous_candidates=const_cases,constant_contiguous_hits=const_hits,archived_rom_suffix_candidates=suffix_cases,archived_rom_suffix_hits=suffix_hits)
print(json.dumps(receipt,indent=2))
