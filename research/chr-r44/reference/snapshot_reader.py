"""Read-only reference capture from an existing regular MBR FAT32 image.
No device opener, sockets or writes. A PC snapshot is NOT live Kaico evidence."""
import argparse,ctypes as C,hashlib,json,os,stat,zlib
from pathlib import Path
from sector_bridge import FixtureSession,SectorClient
class Refused(RuntimeError):pass
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
class Snapshot:
    def __init__(self,path):
        before=os.lstat(path)
        if not stat.S_ISREG(before.st_mode):raise Refused('regular image only')
        self.fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            s=os.fstat(self.fd)
            if not stat.S_ISREG(s.st_mode) or ident(before)!=ident(s) or not s.st_size or s.st_size%512 or s.st_size//512>2**32:raise Refused('invalid snapshot size/type')
            self.identity=ident(s);self.last=s.st_size//512-1;self.trace=[];self.limit=100000
            self.id=hashlib.sha256(repr(self.identity).encode()).digest()[:16]
            self.session=FixtureSession(self.id,1,self.last,self._read);self.client=SectorClient(self.session)
        except BaseException:os.close(self.fd);raise
    def unchanged(self):
        if ident(os.fstat(self.fd))!=self.identity:raise Refused('snapshot changed')
    def _read(self,lba):
        self.unchanged()
        if len(self.trace)>=self.limit:raise Refused('sector budget')
        data=os.pread(self.fd,512,lba*512)
        if len(data)!=512:raise Refused('short sector')
        self.unchanged();self.trace.append({'lba':lba,'sha256':sha(data)});return data
    def close(self):self.client.close();os.close(self.fd)
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
class Row(C.Structure):
    _fields_=[('name',C.c_char*256),('cluster',C.c_uint32),('size',C.c_uint32),('directory',C.c_uint8)]
CB=C.CFUNCTYPE(C.c_uint8,C.c_void_p,C.c_uint32,C.c_void_p)
class Reader:
    def __init__(self,library,snapshot):
        self.lib=C.CDLL(str(Path(library).resolve()));self.snapshot=snapshot;self.ptr=None
        for name,ret,args in [('px43_new',C.c_void_p,[]),('px43_free',None,[C.c_void_p]),('px43_mount',C.c_int,[C.c_void_p,CB,C.c_void_p,C.c_uint32]),('px43_count',C.c_uint,[C.c_void_p]),('px43_row',C.c_int,[C.c_void_p,C.c_uint,C.POINTER(Row)]),('px43_enter',C.c_int,[C.c_void_p,C.c_char_p]),('px43_read',C.c_int,[C.c_void_p,C.c_uint,C.c_void_p,C.c_uint32])]:
            f=getattr(self.lib,name);f.restype=ret;f.argtypes=args
        self.ptr=self.lib.px43_new()
        if not self.ptr:raise MemoryError()
        self.callback=CB(self._sector)
    def _sector(self,ctx,lba,dst):
        try:b=self.snapshot.client.read(lba);C.memmove(dst,b,512);return 0
        except Exception:return 1
    def mount(self):
        if not self.lib.px43_mount(self.ptr,self.callback,None,self.snapshot.last):raise Refused('mount refused')
    def rows(self):
        result=[]
        for i in range(self.lib.px43_count(self.ptr)):
            row=Row()
            if not self.lib.px43_row(self.ptr,i,C.byref(row)):raise Refused('row refused')
            result.append({'name':row.name.decode('ascii'),'directory':bool(row.directory),'size':row.size})
        return result
    def enter(self,name):
        if not self.lib.px43_enter(self.ptr,name.encode('ascii')):raise Refused('directory refused')
    def read(self,name):
        hits=[(i,r['size']) for i,r in enumerate(self.rows()) if r['name']==name and not r['directory']]
        if len(hits)!=1:raise Refused('unknown ROM')
        i,n=hits[0]
        if not 0<n<=8*1024*1024:raise Refused('size refused')
        buf=(C.c_uint8*n)()
        if not self.lib.px43_read(self.ptr,i,buf,n):raise Refused('ROM read refused')
        return bytes(buf)
    def __enter__(self):return self
    def __exit__(self,*_):
        if self.ptr:self.lib.px43_free(self.ptr)
def components(path):
    if not isinstance(path,str) or len(path.encode('ascii'))>255:raise Refused('invalid path')
    if not path:return []
    parts=path.split('/')
    if any(not p or p.startswith('.') or p.endswith((' ','.')) or any(c in '\\:*?"<>|' or not 32<=ord(c)<127 for c in p) for p in parts):raise Refused('invalid path')
    return parts
def capture(library,image,directory='',rom=None):
    parts=components(directory)
    if rom is not None and (len(components(rom))!=1 or not rom.lower().endswith(('.gb','.gbc'))):raise Refused('ROM basename required')
    with Snapshot(image) as s,Reader(library,s) as r:
        r.mount()
        for part in parts:r.enter(part)
        rows=r.rows();selected=None
        if rom is not None:
            data=r.read(rom);selected={'name':rom,'bytes':len(data),'sha256':sha(data),'crc32':f'{zlib.crc32(data):08x}'}
        s.unchanged()
        return {'schema':'px44-pc-reference-v1','qualification':'offline_snapshot','physical_kaico':False,'disk_bytes':(s.last+1)*512,'directory':directory,'rows':rows,'selected':selected,'trace':s.trace,'sector_count':len(s.trace)}
def compare(reference,observed):
    """Compare ordered sector digest observations only. Does not attest device origin."""
    if reference.get('schema')!='px44-pc-reference-v1' or reference.get('qualification')!='offline_snapshot':raise Refused('invalid reference')
    a=reference.get('trace');b=observed.get('trace')
    if not isinstance(a,list) or not a or not isinstance(b,list) or len(a)!=len(b) or len(a)>100000:raise Refused('trace length')
    for x,y in zip(a,b):
        for obj in (x,y):
            if type(obj)!=dict or set(obj)!={'lba','sha256'} or type(obj['lba'])!=int or not 0<=obj['lba']<2**32 or type(obj['sha256'])!=str or len(obj['sha256'])!=64 or any(c not in '0123456789abcdef' for c in obj['sha256']):raise Refused('invalid sector receipt')
        if x!=y:raise Refused('sector mismatch')
    return {'matched_sectors':len(a),'same_order_and_hash':True,'physical_origin_attested':False}
def verify_sector(reference,lba,sector_file):
    """Compare one separate 512-byte observation to an offline reference, not provenance."""
    if type(lba) is not int or not 0<=lba<2**32:raise Refused('invalid LBA')
    if reference.get('schema')!='px44-pc-reference-v1' or reference.get('qualification')!='offline_snapshot':raise Refused('invalid reference')
    matches={x['sha256'] for x in reference['trace'] if x['lba']==lba}
    if len(matches)!=1:raise Refused('missing/ambiguous reference LBA')
    with Snapshot(sector_file) as obs:
        if obs.last!=0:raise Refused('observation must be exactly 512 bytes')
        got=sha(obs.client.read(0));obs.unchanged()
    if got not in matches:raise Refused('sector mismatch')
    return {'lba':lba,'bytes':512,'sha256':got,'match':True,'physical_origin_attested':False}
def load_json_file(path):
    before=os.lstat(path)
    if not stat.S_ISREG(before.st_mode) or not 0<before.st_size<=16*1024*1024:raise Refused('bounded regular JSON only')
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        if ident(os.fstat(f.fileno()))!=ident(before):raise Refused('JSON source changed')
        raw=f.read(16*1024*1024+1)
        if len(raw)!=before.st_size or ident(os.fstat(f.fileno()))!=ident(before):raise Refused('JSON source changed')
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise Refused('duplicate JSON key')
            d[k]=v
        return d
    obj=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(obj,dict):raise Refused('JSON object required')
    return obj
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('capture');a.add_argument('--library',required=True);a.add_argument('--image',required=True);a.add_argument('--directory',default='');a.add_argument('--rom')
    c=sub.add_parser('compare');c.add_argument('reference');c.add_argument('observed')
    v=sub.add_parser('verify-sector');v.add_argument('reference');v.add_argument('lba',type=int);v.add_argument('sector_file')
    args=p.parse_args()
    try:
        if args.cmd=='capture':result=capture(args.library,args.image,args.directory,args.rom)
        elif args.cmd=='compare':result=compare(load_json_file(args.reference),load_json_file(args.observed))
        else:result=verify_sector(load_json_file(args.reference),args.lba,args.sector_file)
    except (Refused,OSError,UnicodeError,ValueError) as e:p.exit(1,f'Refused: {e}\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
