"""Fail-closed offline FAT32 geometry and sector request policy.
No device APIs. Sector contents/capacity must come from separately qualified
read-only provider. Python reference only, not cartridge driver.
Supports explicitly selected primary FAT32 MBR partition only.
"""
from dataclasses import dataclass

SECTOR_SIZE=512
LBA_LIMIT=1<<32
MAX_DATA_CLUSTER=0x0fffffef
MIN_FAT32_CLUSTERS=65525
FAT32_TYPES=(0x0b,0x0c)
class GeometryError(ValueError): pass
def require(condition,reason):
    if not condition: raise GeometryError(reason)
def integer(n,name):
    require(type(n) is int,name+': integral value required')
    return n
def read16(buf,off):
    return int.from_bytes(buf[off:off+2],'little')
def read32(buf,off):
    return int.from_bytes(buf[off:off+4],'little')
def valid_sector(buf,name):
    require(isinstance(buf,(bytes,bytearray,memoryview)) and len(buf)==SECTOR_SIZE,
            name+': exact 512-byte sector required')
    require(bytes(buf[510:512])==b'\x55\xaa',name+': missing boot signature')
def check_card_lba(card_sectors,lba,count=1):
    """Overflow-safe bootstrap or independent capacity gate."""
    cap=integer(card_sectors,'capacity')
    lba=integer(lba,'LBA')
    count=integer(count,'count')
    require(0<cap<=LBA_LIMIT,'card capacity not addressable by 32-bit LBA')
    require(0<=lba<cap and 0<count<=cap-lba,'request outside card or empty')
    require(lba<LBA_LIMIT and count<=LBA_LIMIT-lba,
            'request overflows 32-bit LBA space')
    return lba
@dataclass(frozen=True)
class Partition:
    start:int
    end:int
    card_sectors:int
    index:int
    kind:int
def select_partition(mbr,card_sectors,partition_index=0):
    """Validate MBR and selected primary FAT32 partition before BPB read."""
    check_card_lba(card_sectors,0)
    valid_sector(mbr,'MBR')
    i=integer(partition_index,'partition index')
    require(0<=i<4,'primary partition index outside 0..3')
    entries=[]
    for n in range(4):
        off=446+16*n
        ent=mbr[off:off+16]
        boot,kind=ent[0],ent[4]
        start,size=read32(ent,8),read32(ent,12)
        require(boot in (0,0x80),'invalid MBR boot flag')
        if kind==0:
            require(not(start or size or boot),'nonempty unused partition')
            entries.append(None);continue
        require(kind!=0xee,'GPT protective/hybrid MBR unsupported')
        require(start>0 and size>0,'empty or sector-zero partition')
        check_card_lba(card_sectors,start,size)
        entries.append(Partition(start,start+size,card_sectors,n,kind))
    for a in range(4):
        for b in range(a+1,4):
            x,y=entries[a],entries[b]
            if x and y:
                require(x.end<=y.start or y.end<=x.start,'overlapping MBR partitions')
    p=entries[i]
    require(p is not None and p.kind in FAT32_TYPES,
            'selected partition not primary FAT32 (0x0b/0x0c)')
    return p
partition=select_partition
@dataclass(frozen=True)
class Geometry:
    card_sectors:int
    partition_start:int
    partition_end:int
    volume_end:int
    sectors_per_cluster:int
    reserved_sectors:int
    fat_count:int
    first_fat_start:int
    active_fat:int
    fat_start:int
    fat_sectors:int
    data_start:int
    cluster_count:int
    max_cluster:int
    root_cluster:int
    mirrored:bool
    def check_lba(self,lba,count=1):
        """Mounted-volume gate: all requested sectors within selected BPB volume."""
        check_card_lba(self.card_sectors,lba,count)
        require(self.partition_start<=lba<self.volume_end and count<=self.volume_end-lba,
                'request outside mounted volume')
        return lba
    def cluster_lba(self,cluster):
        """Map valid data cluster to first sector, proving full cluster fits."""
        cluster=integer(cluster,'cluster')
        require(2<=cluster<=self.max_cluster,'cluster outside valid data range')
        lba=self.data_start+(cluster-2)*self.sectors_per_cluster
        return self.check_lba(lba,self.sectors_per_cluster)
def validate(mbr,bpb,card_sectors,partition_index=0):
    p=select_partition(mbr,card_sectors,partition_index)
    valid_sector(bpb,'BPB')
    require(read16(bpb,11)==SECTOR_SIZE,'only 512 byte logical sectors supported')
    spc=bpb[13]
    require(spc in (1,2,4,8,16,32,64,128),'invalid sectors per cluster')
    require(spc<=64,'cluster size above 32KiB unsupported by policy')
    res=read16(bpb,14);nf=bpb[16]
    require(res>0,'missing reserved sectors')
    require(nf in (1,2),'only 1 or 2 FAT copies supported')
    require(read16(bpb,17)==0 and read16(bpb,19)==0 and read16(bpb,22)==0,
            'nonzero FAT12/16 fields in FAT32 BPB')
    require(read32(bpb,28)==p.start,'BPB hidden-sector offset disagrees with partition')
    total=read32(bpb,32);fsz=read32(bpb,36)
    require(total>0 and total<=p.end-p.start,'volume length outside selected partition')
    require(fsz>0,'empty FAT')
    flags=read16(bpb,40)
    require(flags & ~0x008f==0,'reserved FAT32 extended flags set')
    mirrored=not bool(flags&0x80)
    active=flags&15
    if mirrored:
        require(active==0,'inactive FAT index in mirrored mode nonzero (strict policy)')
    else:
        require(active<nf,'active FAT index exceeds FAT copies')
    require(read16(bpb,42)==0,'unsupported FAT32 filesystem version')
    for name,field in [('FSInfo',48),('backup boot',50)]:
        v=read16(bpb,field)
        require(v in (0,0xffff) or v<res,name+' outside reserved area')
    require(res<total,'reserved sectors consume volume')
    require(fsz<=(total-res)//nf,'FAT copies consume or overflow volume')
    metadata=res+nf*fsz
    require(metadata<total,'no data sectors')
    ncl=(total-metadata)//spc
    require(MIN_FAT32_CLUSTERS<=ncl<=MAX_DATA_CLUSTER-1,
            'cluster count not valid FAT32 data range')
    require(fsz*(SECTOR_SIZE//4)>=ncl+2,'FAT too short for all data clusters')
    maxcl=ncl+1
    root=read32(bpb,44)
    require(2<=root<=maxcl,'root cluster outside data range')
    data_start=p.start+metadata
    geom=Geometry(p.card_sectors,p.start,p.end,p.start+total,spc,res,nf,p.start+res,
                  active,p.start+res+active*fsz,fsz,data_start,ncl,maxcl,root,mirrored)
    geom.check_lba(geom.first_fat_start,nf*fsz)
    geom.check_lba(geom.fat_start,fsz)
    geom.cluster_lba(2)
    geom.cluster_lba(maxcl)
    geom.cluster_lba(root)
    return geom
