"""R42: sparse, synthetic FAT32 disk image -> unchanged R40 C -> file bytes.
No actual devices, no hardware commands. Only regular, temporary image files."""
import ctypes as C, hashlib, json, os, stat, struct, tempfile, zlib
from pathlib import Path
D=Path(__file__).parent
BASE,RES,FSZ,SECTORS=64,32,600,600000
FAT=BASE+RES;DATA=FAT+2*FSZ;CAP=BASE+SECTORS
EOC=0x0fffffff
def p16(n):return struct.pack('<H',n)
def p32(n):return struct.pack('<I',n)
def lba(c):return DATA+(c-2)*8
def sfn(alias,cluster,size,attr=0x20):
    assert len(alias)==11
    b=bytearray(32);b[:11]=alias;b[11]=attr;b[20:22]=p16(cluster>>16);b[26:28]=p16(cluster&0xffff);b[28:32]=p32(size)
    return bytes(b)
def lfn(name,s):
    checksum=0
    for v in s[:11]:checksum=(((checksum>>1)|((checksum&1)<<7))+v)&255
    units=list(name.encode('ascii'))+[0]
    units += [0xffff]*((-len(units))%13);r=[]
    for j in range(len(units)//13):
        b=bytearray(32);b[0]=j+1|(0x40 if j==len(units)//13-1 else 0);b[11]=15;b[13]=checksum
        for off,v in zip((1,3,5,7,9,14,16,18,20,22,24,28,30),units[j*13:j*13+13]):b[off:off+2]=p16(v)
        r.insert(0,bytes(b))
    return b''.join(r)+s
def bytes_fixture(n,seed):return bytes(((i*17+(i>>8)*13+seed)&255) for i in range(n))
PAYLOADS={'ALPHA.GB':bytes_fixture(32768,3),'Pixsel Lab Demo.gbc':bytes_fixture(32768,17),'MILO.GBC':bytes_fixture(32769,29)}
CHAINS={'ALPHA.GB':list(range(10,18)),'Pixsel Lab Demo.gbc':list(range(30,45,2)),'MILO.GBC':list(range(60,69))}
def build(path,variant='good'):
    with open(path,'xb') as f:
        f.truncate(CAP*512)
        def put(addr,data):f.seek(addr*512);f.write(data)
        m=bytearray(512);m[450]=12;m[454:458]=p32(BASE);m[458:462]=p32(SECTORS);m[510:]=b'\x55\xaa'
        b=bytearray(512);b[:3]=b'\xeb\x58\x90';b[3:11]=b'PIXSEL42';b[11:13]=p16(512);b[13]=8;b[14:16]=p16(RES);b[16]=2;b[21]=248;b[28:32]=p32(BASE);b[32:36]=p32(SECTORS);b[36:40]=p32(FSZ);b[44:48]=p32(2);b[64]=0x80;b[66]=0x29;b[71:82]=b'PIXSEL CARD';b[82:90]=b'FAT32   ';b[510:]=b'\x55\xaa'
        if variant=='bad_bpb':b[13]=3
        put(0,m);put(BASE,b)
        fat=bytearray(512);fat[:8]=p32(0xffffff8)+p32(EOC)
        for chain in ([2,5],[50],*CHAINS.values()):
            for c,nxt in zip(chain,chain[1:]+[EOC]):fat[c*4:c*4+4]=p32(nxt)
        if variant=='early_eoc':fat[10*4:10*4+4]=p32(EOC)
        put(FAT,fat)
        if variant=='mirror':fat[10*4:10*4+4]=p32(99)
        put(FAT+FSZ,fat)
        deleted=bytes([0xe5])+bytes(31)
        # First cluster completely occupied by deleted slots. EOC in next cluster.
        put(lba(2),deleted*128)
        alt='NEWTEST.GB' if variant=='new_name' else 'ALPHA.GB'
        a=sfn(b'NEWTEST GB ' if variant=='new_name' else b'ALPHA   GB ',2 if variant=='crosslink' else 10,8192 if variant=='crosslink' else 32768)
        entries=a+lfn('Pixsel Lab Demo.gbc',sfn(b'PIXSEL~1GBC',30,32768))+sfn(b'GB         ',50,0,16)+bytes(32)
        put(lba(5),entries)
        put(lba(50),sfn(b'MILO    GBC',60,32769)+bytes(32))
        for name,chain in CHAINS.items():
            data=PAYLOADS[name]
            for j,c in enumerate(chain):put(lba(c),data[j*4096:(j+1)*4096].ljust(4096,b'\xa5'))
    return alt
class Row(C.Structure):
    _fields_=[('name',C.c_char*32),('cluster',C.c_uint32),('size',C.c_uint32)]
CB=C.CFUNCTYPE(C.c_uint8,C.c_void_p,C.c_uint32,C.c_void_p)
lib=C.CDLL(str(D/'image_reader.so'))
for name,ret,args in [
 ('px42_new',C.c_void_p,[]),('px42_free',None,[C.c_void_p]),
 ('px42_mount',C.c_int,[C.c_void_p,CB,C.c_void_p,C.c_uint32]),('px42_count',C.c_uint,[C.c_void_p]),
 ('px42_row',C.c_int,[C.c_void_p,C.c_uint,C.POINTER(Row)]),('px42_enter_sfn',C.c_int,[C.c_void_p,C.c_char_p]),
 ('px42_read',C.c_int,[C.c_void_p,C.c_uint,C.c_void_p,C.c_uint32])]:
    fn=getattr(lib,name);fn.restype=ret;fn.argtypes=args
class ImageReader:
    def __init__(self,path,fault=None):
        # Refuse devices/FIFOs and symbolic links before and after open. O_NONBLOCK
        # protects against a race replacing an ordinary file with a FIFO.
        if not stat.S_ISREG(os.lstat(path).st_mode):raise ValueError('regular fixture only')
        self.fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            s=os.fstat(self.fd)
            if not stat.S_ISREG(s.st_mode) or s.st_size%512 or not s.st_size:raise ValueError('invalid image')
            self.identity=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
            self.last=s.st_size//512-1
            self.calls=[];self.fault=fault;self.ptr=lib.px42_new()
            if not self.ptr:raise MemoryError
        except BaseException:
            os.close(self.fd);raise
        self.callback=CB(self.sector)
    def sector(self,ctx,addr,dst):
        self.calls.append(addr)
        try:
            s=os.fstat(self.fd)
            if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=self.identity or addr>self.last or addr==self.fault:return 1
            b=os.pread(self.fd,512,addr*512)
            if len(b)!=512:return 1
            C.memmove(dst,b,512);return 0
        except OSError:return 1
    def mount(self):return bool(lib.px42_mount(self.ptr,self.callback,None,self.last))
    def rows(self):
        rows=[]
        for i in range(lib.px42_count(self.ptr)):
            r=Row();assert lib.px42_row(self.ptr,i,C.byref(r))
            rows.append((r.name.decode('ascii'),r.size,r.cluster))
        return rows
    def enter(self,alias):return bool(lib.px42_enter_sfn(self.ptr,alias))
    def read(self,name):
        matches=[(i,r) for i,r in enumerate(self.rows()) if r[0].casefold()==name.casefold()]
        if len(matches)!=1:raise ValueError('unknown/ambiguous title')
        i,r=matches[0];size=r[1]
        if not 0<size<=8*1024*1024:raise ValueError('size policy')
        buf=(C.c_uint8*size)(*([0x77]*size))
        if not lib.px42_read(self.ptr,i,buf,size):
            assert not any(buf)
            raise IOError('read rejected, no published bytes')
        return bytes(buf)
    def close(self):lib.px42_free(self.ptr);os.close(self.fd)
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
def digest(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while x:=f.read(1024*1024):h.update(x)
    return h.hexdigest()
def test():
    out=[]
    with tempfile.TemporaryDirectory(prefix='r42-synthetic-') as tmp:
        p=Path(tmp)/'good.img';build(p)
        before=digest(p)
        with ImageReader(p) as r:
            assert r.mount();rows=r.rows();assert [a[0] for a in rows]==['ALPHA.GB','Pixsel Lab Demo.gbc']
            files={}
            for name,_,_ in rows:
                data=r.read(name);assert data==PAYLOADS[name]
                files[name]={'bytes':len(data),'crc32':f'{zlib.crc32(data):08x}','sha256':hashlib.sha256(data).hexdigest()}
            assert r.enter(b'GB         ');nested=r.rows();assert nested==[('MILO.GBC',32769,60)]
            data=r.read('MILO.GBC');assert data==PAYLOADS['MILO.GBC']
            files['GB/MILO.GBC']={'bytes':len(data),'crc32':f'{zlib.crc32(data):08x}','sha256':hashlib.sha256(data).hexdigest()}
            out.append({'case':'root_fragmented_and_nested','rows':rows,'nested':nested,'files':files,'reads':len(r.calls)})
        assert digest(p)==before;out.append({'case':'image_unchanged','sha256':before})
        for variant in ('bad_bpb','early_eoc','mirror','crosslink','new_name'):
            p=Path(tmp)/(variant+'.img');name=build(p,variant)
            with ImageReader(p) as r:
                ok=r.mount()
                if variant=='bad_bpb':assert not ok and not r.rows()
                elif variant=='new_name':
                    assert ok and r.rows()[0][0]==name and r.read(name)==PAYLOADS['ALPHA.GB']
                else:
                    assert ok;start=len(r.calls)
                    try:r.read('ALPHA.GB')
                    except IOError:assert not r.rows() and all(addr<DATA for addr in r.calls[start:])
                    else:raise AssertionError('invalid chain accepted')
                out.append({'case':variant,'reads':len(r.calls),'mount':ok})
        with ImageReader(Path(tmp)/'good.img',fault=lba(10)+3) as r:
            assert r.mount()
            try:r.read('ALPHA.GB')
            except IOError:assert not r.rows()
            else:raise AssertionError('fault accepted')
            out.append({'case':'mid_file_fault_latches','reads':len(r.calls)})
        with ImageReader(Path(tmp)/'good.img') as r:
            assert r.mount();assert not r.enter(b'..         ');assert not r.enter(b'MISSING    ')
            assert r.rows();out.append({'case':'invalid_and_missing_folder_refused'})
        try:ImageReader(Path(tmp)/'absent.img')
        except FileNotFoundError:out.append({'case':'absent_media_refused'})
        else:raise AssertionError('absent media')
    return out
if __name__=='__main__':
    records=test();print(json.dumps({'cases':len(records),'results':records,'physical_io':False,'write_backend':False,'snapshot_only':True},indent=2))
