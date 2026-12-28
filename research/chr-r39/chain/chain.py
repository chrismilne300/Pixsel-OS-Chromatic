"""Read-only FAT32 chain preflight after verified geometry. Caller supplies sector read.
No firmware output, device API, or physical I/O. Strict bounded host reference.
"""
from dataclasses import dataclass

MASK=0x0fffffff
EOC=0x0ffffff8
BAD=0x0ffffff7
RESERVED=0x0ffffff0
MAX_CLUSTERS=65536  # bounded host resource budget; exceeding fails closed
class ChainError(ValueError): pass
def require(ok,reason):
    if not ok: raise ChainError(reason)

@dataclass(frozen=True)
class Plan:
    kind:str
    clusters:tuple
    extents:tuple
    size:int|None
    def allows(self,lba,count):
        # Restrict a read to one extent. Split multi-cluster requests rather than
        # assume adjacency across extents or use padding beyond the final sector.
        return type(lba) is int and type(count) is int and count>0 and any(
            start<=lba<start+n and count<=start+n-lba for start,n in self.extents)

class ChainPreflight:
    """Instance tied to one immutable, validated geometry; discard after any fault.
    Caller must invalidate outstanding plans and never use them after a fault.
    """
    def __init__(self,geometry,read,max_clusters=MAX_CLUSTERS):
        require(type(max_clusters) is int and 1<=max_clusters<=MAX_CLUSTERS,'cluster_budget')
        self.g=geometry; self.read=read; self.limit=max_clusters
        self.latched=False;self._plans=[]
    def _link(self,c):
        g=self.g
        require(type(c) is int and 2<=c<=g.max_cluster,'cluster_range')
        sec,at=divmod(c*4,512)
        require(sec<g.fat_sectors,'fat_range')
        # Geometry policy selects one FAT when mirroring disabled; where mirrored,
        # use primary FAT plus mirror(s) and compare normalized 28-bit values.
        bases=tuple(g.first_fat_start+i*g.fat_sectors for i in range(g.fat_count)) if g.mirrored else (g.fat_start,)
        values=[]
        for base in bases:
            lba=base+sec
            try:
                g.check_lba(lba,1)
                b=self.read(lba)
            except (OSError,ValueError,KeyError) as e: raise ChainError('sector_failure') from e
            require(isinstance(b,(bytes,bytearray)) and len(b)==512,'sector_size')
            values.append(int.from_bytes(b[at:at+4],'little')&MASK)
        require(values and len(set(values))==1,'fat_mirror_mismatch')
        value=values[0]
        if value>=EOC: return None
        if value==BAD: raise ChainError('bad_cluster')
        if value==0: raise ChainError('free_cluster')
        if value==1 or value>=RESERVED: raise ChainError('reserved_cluster')
        require(2<=value<=g.max_cluster,'cluster_range')
        return value
    def plan(self,start,*,kind='directory',size=None):
        require(not self.latched,'latched')
        try:
            plan=self._plan(start,kind,size);self._plans.append(plan);return plan
        except ChainError:
            self.latched=True;self._plans.clear()
            raise
    def authorize(self,plan,lba,count):
        """Fail closed; only a plan minted by this still-valid session is accepted."""
        if self.latched: return False
        return any(plan is p for p in self._plans) and plan.allows(lba,count)
    def _plan(self,start,kind,size):
        g=self.g
        require(kind in ('file','directory'),'kind')
        if kind=='file':
            require(type(size) is int and 0<=size<=0xffffffff,'file_size')
            if size==0:
                require(type(start) is int and start==0,'zero_size_cluster')
                return Plan(kind,(),(),0)
            needed=(size+g.sectors_per_cluster*512-1)//(g.sectors_per_cluster*512)
            require(needed<=g.cluster_count,'size_exceeds_volume')
            require(needed<=self.limit,'chain_budget')
        else:
            require(size is None,'directory_size')
            needed=None
        c=start; chain=[];extents=[];seen=set()
        while True:
            require(type(c) is int and 2<=c<=g.max_cluster,'start_or_next_cluster')
            require(c not in seen,'cluster_loop')
            require(len(chain)<self.limit,'chain_budget')
            seen.add(c);chain.append(c)
            try:
                lba=g.cluster_lba(c)
                g.check_lba(lba,g.sectors_per_cluster)
            except ValueError as e: raise ChainError('cluster_extent') from e
            extents.append((lba,g.sectors_per_cluster))
            nxt=self._link(c)
            if needed is not None:
                if len(chain)==needed:
                    require(nxt is None,'overallocated_chain')
                    break
                require(nxt is not None,'early_eoc')
            elif nxt is None:break
            c=nxt
        # Publish no extents before successful whole-chain preflight.
        if needed:
            last=(size+511)//512-(len(chain)-1)*g.sectors_per_cluster
            extents[-1]=(extents[-1][0],last)
        return Plan(kind,tuple(chain),tuple(extents),size)
