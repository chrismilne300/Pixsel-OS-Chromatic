"""Host-only sparse FAT32 sector fixture with recovered Pixsel ROM payloads.
Args: R42 image directory, R42 Link directory, R43 transport directory,
pinned upstream library.py, PXR36C.gb, PXR37C.gb."""
import ctypes as C,hashlib,io,json,sys,urllib.parse,zlib
from pathlib import Path
from types import MappingProxyType
sys.path[:0]=sys.argv[1:4]
from fixture_test import sfn,lfn,p16,p32
from pixsel_readonly import FixtureReadOnlyClient,Refused,KAICO,MEDIA_ID,MEDIA_EPOCH
from sector_bridge import FixtureSession,SectorClient
source=sys.argv[4];roms=[Path(x).read_bytes() for x in sys.argv[5:7]]
def sha(b):return hashlib.sha256(b).hexdigest()
assert [sha(x) for x in roms]==['b1524504907ebf8539d3a8fa268a40212b8e1257d3f2e1bac683d5a190706c59','a9f121c8b4d59adff8fd3659468a0fc0da2cf1e7d51669d3b3aeceeeed22acf7']
CAP=8053063680//512;BASE=64;RES=32;FSZ=15360;DATA=BASE+RES+2*FSZ
LONG='Pixsel OS R37C original research cartridge diagnostic.gb'
def build(variant='normal'):
    fat={0:0xffffff8,1:0xfffffff};blocks={};expected={};nxt=100
    def put(lba,data):
        for i in range(0,len(data),512):blocks[lba+i//512]=bytes(data[i:i+512]).ljust(512,b'\0')
    def chain(cs,payload):
        for i,c in enumerate(cs):
            assert c not in fat;fat[c]=cs[i+1] if i+1<len(cs) else 0xfffffff
            put(DATA+(c-2)*8,payload[i*4096:(i+1)*4096].ljust(4096,b'\0'))
    def file(name,alias,blob,fragment=False):
        nonlocal nxt
        cs=list(range(nxt,nxt+16,2)) if fragment else list(range(nxt,nxt+8));nxt+=16;chain(cs,blob);expected[name]=blob
        return lfn(name.rsplit('/',1)[-1],sfn(alias,cs[0],len(blob)))
    root=sfn(b'GB         ',3,0,16)+lfn('ROM Hacks',sfn(b'ROMHAC~1   ',4,0,16))+file('PXR36C.GB',b'PXR36C  GB ',roms[0])
    if variant=='duplicate':root+=file('pxr36c.gb',b'DUP     GB ',roms[1])
    if variant=='ancestor':root+=sfn(b'CYCLE      ',2,0,16)
    if variant=='rename':root+=file('Renamed original.gb',b'RENAMED GB ',roms[1])
    gb=b''.join(file(f'GB/Pixsel test copy {i:03d}.gb',f'TEST{i:04d}GB '.encode(),roms[i%2],i==44) for i in range(45))
    nested=lfn('Research Builds',sfn(b'RESEAR~1   ',5,0,16))+sfn(b'IGNORED SAV',0,0)
    research=file('ROM Hacks/Research Builds/'+LONG,b'PIXSEL~1GB ',roms[1],True)
    chain([2],root+bytes(32));chain([3,6],gb+bytes(32));chain([4],nested+bytes(32));chain([5],research+bytes(32))
    m=bytearray(512);m[450]=12;m[454:458]=p32(BASE);m[458:462]=p32(CAP-BASE);m[510:]=b'\x55\xaa'
    b=bytearray(512);b[:3]=b'\xeb\x58\x90';b[3:11]=b'PIXSEL43';b[11:13]=p16(512);b[13]=8;b[14:16]=p16(RES);b[16]=2;b[21]=248;b[28:32]=p32(BASE);b[32:36]=p32(CAP-BASE);b[36:40]=p32(FSZ);b[44:48]=p32(2);b[64]=0x80;b[66]=0x29;b[71:82]=b'PIXSEL CARD';b[82:90]=b'FAT32   ';b[510:]=b'\x55\xaa'
    put(0,m);put(BASE,b);sectors={}
    for c,n in fat.items():
        sec=sectors.setdefault(c//128,bytearray(512));sec[c%128*4:c%128*4+4]=p32(n)
    for sec,data in sectors.items():put(BASE+RES+sec,data);put(BASE+RES+FSZ+sec,data)
    if variant=='mirror':
        addr=BASE+RES+FSZ;bad=bytearray(blocks[addr]);bad[8:12]=p32(3);put(addr,bad)
    return MappingProxyType(blocks),expected
class Row(C.Structure):
    _fields_=[('name',C.c_char*256),('cluster',C.c_uint32),('size',C.c_uint32),('directory',C.c_uint8)]
CB=C.CFUNCTYPE(C.c_uint8,C.c_void_p,C.c_uint32,C.c_void_p)
lib=C.CDLL(str(Path(__file__).with_name('catalogue43.so')))
for name,ret,args in [('px43_new',C.c_void_p,[]),('px43_free',None,[C.c_void_p]),('px43_mount',C.c_int,[C.c_void_p,CB,C.c_void_p,C.c_uint32]),('px43_count',C.c_uint,[C.c_void_p]),('px43_row',C.c_int,[C.c_void_p,C.c_uint,C.POINTER(Row)]),('px43_enter',C.c_int,[C.c_void_p,C.c_char_p]),('px43_read',C.c_int,[C.c_void_p,C.c_uint,C.c_void_p,C.c_uint32])]:
    fn=getattr(lib,name);fn.restype=ret;fn.argtypes=args
class Reader:
    def __init__(self,blocks,epoch=1,corrupt=False):
        self.ptr=lib.px43_new();assert self.ptr
        self.session=FixtureSession(b'PIXSEL-R43-IMAGE',epoch,CAP-1,lambda lba:blocks.get(lba,bytes(512)))
        def exchange(req):
            out=self.session.exchange(req);return out[:-1]+bytes([out[-1]^1]) if corrupt else out
        self.client=SectorClient(self.session,exchange);self.callback=CB(self.cb)
    def cb(self,ctx,addr,dst):
        try:b=self.client.read(addr);C.memmove(dst,b,512);return 0
        except Exception:return 1
    def mount(self):return bool(lib.px43_mount(self.ptr,self.callback,None,CAP-1))
    def enter(self,name):return bool(lib.px43_enter(self.ptr,name.encode('ascii')))
    def rows(self):
        result=[]
        for i in range(lib.px43_count(self.ptr)):
            row=Row();assert lib.px43_row(self.ptr,i,C.byref(row));result.append((row.name.decode('ascii'),bool(row.directory),row.size))
        return result
    def read(self,name):
        hits=[(i,s) for i,(n,d,s) in enumerate(self.rows()) if n==name and not d]
        if len(hits)!=1:raise Refused('missing ROM')
        i,size=hits[0]
        if not 0<size<=8*1024*1024:raise Refused('size')
        buf=(C.c_uint8*size)()
        if not lib.px43_read(self.ptr,i,buf,size):assert not any(buf);raise Refused('read failed')
        return bytes(buf)
    def __enter__(self):return self
    def __exit__(self,*_):self.client.close();lib.px43_free(self.ptr)
class Response(io.BytesIO):
    def __init__(self,b,headers=None):super().__init__(b);self.headers=headers or {};self.status=200
def wire(x):return json.dumps(x).encode()
class Endpoint:
    def __init__(self,blocks):self.blocks=blocks;self.epoch=1;self.present=True;self.requests=[];self.sectors=0;self.flip=False
    def __call__(self,req,timeout=0):
        u=urllib.parse.urlsplit(req.full_url);m=req.get_method();route=u.path;self.requests.append((m,route))
        if (m,route)==('POST','/api/session'):return Response(wire({'token':'a'*32,'api_version':1}))
        assert m=='GET' and req.get_header('X-chromagic-token')=='a'*32
        if route=='/api/media':return Response(wire({'backend':KAICO,'media_id':'r43-fixture','epoch':self.epoch,'read_only':True,'present':self.present,'qualification':'fixture'}))
        if not self.present or req.get_header(MEDIA_ID.capitalize())!='r43-fixture' or req.get_header(MEDIA_EPOCH.capitalize())!=str(self.epoch):raise Refused('media changed')
        rel=urllib.parse.parse_qs(u.query)['path'][0][1:];parts=rel.split('/') if rel else []
        dirs=parts if route=='/api/list' else parts[:-1]
        with Reader(self.blocks,self.epoch) as r:
            if not r.mount() or any(not r.enter(d) for d in dirs):raise Refused('path refused')
            if route=='/api/list':body=b''.join(wire({'name':n,'directory':d,'size':s})+b'\n' for n,d,s in r.rows())
            elif route in ('/api/file','/api/checksum'):
                data=r.read(parts[-1]);body=data if route=='/api/file' else wire({'crc32':f'{zlib.crc32(data):08x}','bytes':len(data)})
            else:raise Refused('unknown route')
            self.sectors+=r.client.successful_reads
        hdr={MEDIA_ID:'r43-fixture',MEDIA_EPOCH:str(self.epoch)}
        if route=='/api/file' and self.flip:self.epoch+=1
        return Response(body,hdr)
def refuses(action):
    try:action()
    except Refused:return
    raise AssertionError('unexpected success')
def digest(blocks):return sha(b''.join(n.to_bytes(4,'big')+b for n,b in sorted(blocks.items())))
def main():
    results=[];blocks,expected=build();before=digest(blocks);ep=Endpoint(blocks);client=FixtureReadOnlyClient(source,ep,KAICO)
    assert client.list_directory()==[('GB',True,0),('ROM Hacks',True,0),('PXR36C.GB',False,32768)]
    rows=client.list_directory('GB');assert len(rows)==45 and rows[-1][0]=='Pixsel test copy 044.gb'
    results.append({'case':'45 real-ROM payload filenames','count':len(rows)})
    assert client.list_directory('ROM Hacks/Research Builds')==[(LONG,False,32768)]
    results.append({'case':'nested full LFN','name':LONG})
    for key in ['PXR36C.GB','GB/Pixsel test copy 044.gb','ROM Hacks/Research Builds/'+LONG]:
        b=client.read_rom(key);assert b==expected[key]
        results.append({'case':'original ROM readback','path':key,'sha256':sha(b),'bytes':len(b)})
    assert digest(blocks)==before
    results.append({'case':'all populated fixture sectors unchanged','sha256':before})
    with Reader(blocks,corrupt=True) as r:assert not r.mount() and r.client.closed and r.client.calls==1 and not r.rows()
    results.append({'case':'wire CRC failure terminal'})
    ep.present=False;refuses(client.list_directory);ep.present=True
    results.append({'case':'absent media refused'})
    ep.flip=True;refuses(lambda:client.read_rom('PXR36C.GB'))
    results.append({'case':'mid-read epoch swap refused'})
    for variant in ['duplicate','ancestor','mirror','rename']:
        other=Endpoint(build(variant)[0]);a=FixtureReadOnlyClient(source,other,KAICO)
        if variant in ['duplicate','mirror']:refuses(a.list_directory)
        elif variant=='ancestor':refuses(lambda:a.list_directory('CYCLE'))
        else:assert ('Renamed original.gb',False,32768) in a.list_directory();assert a.read_rom('Renamed original.gb')==roms[1]
        results.append({'case':variant})
    assert all(m=='GET' or (m,r)==('POST','/api/session') for m,r in ep.requests)
    print(json.dumps({'cases':len(results),'results':results,'fixture_disk_bytes':CAP*512,'partition_start':BASE,'cluster_bytes':4096,'http_calls':len(ep.requests),'sector_exchanges':ep.sectors,'physical_io':False,'real_network':False},indent=2))
if __name__=='__main__':main()
