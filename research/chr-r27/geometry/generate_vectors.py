"""Generate strict C geometry test expectations using exact R06 Python oracle."""
from pathlib import Path
import sys, hashlib, json, random, struct
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
p=root/'chr_r06_fat32_model.py'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='739a9025a12b897c7646aec5e3c1696e43ec8cf09d763ace401689e0e039c806'
sys.path.insert(0,str(root))
import chr_r06_fat32_model as r
def u16(n):return struct.pack('<H',n)
def u32(n):return struct.pack('<I',n)
v=[]
def base(mbr=True):
 cap,s=r.make_volume(mbr);return cap,{k:s[k] for k in (0,r.START) if k in s}
def add(name,fmt,cap,s):
 assert 0<=cap<=0xffffffff
 data=r.FixtureMedia(cap,s) if cap else None
 try:
  if data is None: raise r.ReadFault("capacity")
  g=r.geometry(data,{1:'superfloppy',2:'mbr'}.get(fmt,'invalid'))
  expected=[g.start,g.end,g.reserved,g.fatsz,g.spc,g.root,g.clusters,g.data]
 except r.ReadFault:expected=[]
 # C intentionally rejects unrecognized format and zero capacity before callback.
 reads=[] if fmt not in (1,2) or data is None else data.reads
 v.append(dict(name=name,kind=fmt,capacity=cap,sectors={str(k):b.hex() for k,b in s.items()},expected=expected,reads=reads))
def mutate(name,off,b,*,mbr=True,where=None):
 cap,s=base(mbr);r.modify(s,where if where is not None else (r.START if mbr else 0),off,b)
 add(name,2 if mbr else 1,cap,s)
for mbr in (False,True):
 cap,s=base(mbr);add('valid_mbr' if mbr else 'valid_super',2 if mbr else 1,cap,s)
cap,s=base();add('invalid_kind',0,cap,s);add('zero_capacity',2,0,s);add('capacity_short',2,cap-1,s)
add('missing_lba0',2,cap,{r.START:s[r.START]})
add('missing_boot',2,cap,{0:s[0]})
for label,off,b in [
 ('boot_signature',510,b'\x00\x00'),('jump',0,b'\x00'),('bps',11,u16(4096)),
 ('spc0',13,b'\0'),('spc3',13,b'\3'),('spc128',13,b'\x80'),
 ('reserved0',14,u16(0)),('onefat',16,b'\x01'),('threefat',16,b'\x03'),
 ('root_entries',17,u16(1)),('total16',19,u16(1)),('fat16',22,u16(1)),
 ('hidden',28,u32(0)),('total0',32,u32(0)),('fatsz0',36,u32(0)),
 ('table_small',36,u32(1)),('table_overflow',36,u32(0xffffffff)),
 ('single_active',40,u16(0x80)),('version',42,u16(1)),
 ('root1',44,u32(1)),('root_high',44,u32(0xffffffff)),
 ('total_equal_overhead',32,u32(r.RESERVED+2*r.FAT)),('total_volume_overflow',32,u32(0xffffffff)),
 ('clusters_min_minus1',32,u32(r.RESERVED+2*r.FAT+65524)),
 ('clusters_min',32,u32(r.RESERVED+2*r.FAT+65525)),
 ('root_high_valid',44,u32(r.CLUSTERS+1)),('root_high_invalid',44,u32(r.CLUSTERS+2)),
]:mutate(label,off,b)
for label,off,b in [
 ('mbr_sig',510,b'\0\0'),('mbr_bad_bootable',446,b'\x01'),('mbr_active_ok',446,b'\x80'),
 ('mbr_lba0b_ok',450,b'\x0b'),('mbr_nonfat',450,b'\x07'),
 ('mbr_start0',454,u32(0)),('mbr_count0',458,u32(0)),('mbr_count_overflow',458,u32(0xffffffff)),
 ('mbr_nonzero_unused',462,b'\1'),('mbr_no_partition',446,bytes(16)),
]:mutate(label,off,b,where=0)
# Valid near-maximum representable MBR, where unsigned addition could wrap.
cap,s=base();newstart=0xfffe0000
m,b=s[0],s[r.START];s={0:m,newstart:b};r.modify(s,0,454,u32(newstart));r.modify(s,newstart,28,u32(newstart))
add('near_max_mbr_valid',2,0xffffffff,s)
r.modify(s,0,458,u32(0x30000));add('near_max_partition_overflow',2,0xffffffff,s)
# Near-maximum valid superfloppy with 64 sectors/cluster, and overflow variants.
cap,s=base(False);r.modify(s,0,13,b'\x40');r.modify(s,0,32,u32(0xffffffff));r.modify(s,0,36,u32(0x90000))
add('max_capacity_valid',1,0xffffffff,s)
# 28-bit FAT32 cluster count hard upper boundary; test exact and +1.
for c in (0x0fffffee,0x0fffffef):
 fat=(c+129)//128;cap=r.RESERVED+2*fat+c
 _,s=base(False);r.modify(s,0,36,u32(fat));r.modify(s,0,32,u32(cap))
 add('cluster_limit_%08x'%c,1,cap,s)
# Exact FAT size necessary, versus one sector too short.
for fat in ((r.CLUSTERS+129)//128,(r.CLUSTERS+129)//128-1):
 _,s=base(False);cap=r.RESERVED+2*fat+r.CLUSTERS
 r.modify(s,0,32,u32(cap));r.modify(s,0,36,u32(fat))
 add('fat_ceiling_%d'%fat,1,cap,s)
native=v[:]
rng=random.Random(2706)
for i in range(250):
 mbr=bool(rng.getrandbits(1));cap,s=base(mbr)
 off,width=rng.choice([(11,2),(13,1),(14,2),(16,1),(17,2),(19,2),(22,2),(28,4),(32,4),(36,4),(40,2),(42,2),(44,4)])
 value=rng.getrandbits(8*width)
 r.modify(s,r.START if mbr else 0,off,value.to_bytes(width,'little'))
 add('random_%03d'%i,2 if mbr else 1,cap,s)
(out/'vectors.json').write_text(json.dumps(v,indent=2))
lines=['typedef struct {uint16_t off; uint8_t val;} VP;', 'typedef struct {uint32_t lba; const VP *p; uint16_t n;} VS;', 'typedef struct {uint8_t kind; uint32_t cap; const VS *s; uint8_t n; uint8_t ok; uint32_t reads[2]; uint8_t nreads; R27Geometry g;} VV;']
for i,t in enumerate(native):
 sec=[]
 for j,(lba,h) in enumerate(t['sectors'].items()):
  pp=[(k,b) for k,b in enumerate(bytes.fromhex(h)) if b]
  if not pp:pp=[(0,0)]
  name='p_%d_%d'%(i,j);lines.append('static const VP %s[] = {%s};'%(name,','.join('{%d,%d}'%p for p in pp)))
  sec.append('{%sUL,%s,%d}'%(lba,name,len(pp)))
 lines.append('static const VS s_%d[] = {%s};'%(i,','.join(sec) if sec else '{0,0,0}'))
lines.append('static const VV vectors[] = {')
for i,t in enumerate(native):
 rr=(t['reads']+[0,0])[:2];g=t['expected'] or [0]*8
 lines.append('{%d,%dUL,s_%d,%d,%d,{%dUL,%dUL},%d,{%s}}, /* %s */'%(t['kind'],t['capacity'],i,len(t['sectors']),bool(t['expected']),rr[0],rr[1],len(t['reads']),','.join('%dUL'%k for k in g),t['name']))
lines+=['};','#define NVECS %du'%len(native)]
(out/'vectors.h').write_text('\n'.join(lines)+'\n')
print('R06 pinned oracle total vectors',len(v),'native curated',len(native),'valid',sum(bool(t['expected']) for t in v))
