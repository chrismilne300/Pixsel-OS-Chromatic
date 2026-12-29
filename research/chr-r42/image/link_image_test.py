"""Offline pinned upstream WifiTarget -> R42 Link guard -> R40 C -> FAT32 image."""
import io,json,hashlib,sys,tempfile,urllib.parse,zlib
from pathlib import Path
from fixture_test import ImageReader,build,PAYLOADS
sys.path.insert(0,sys.argv[1])
from pixsel_readonly import FixtureReadOnlyClient,Refused,KAICO,MEDIA_ID,MEDIA_EPOCH
source=sys.argv[2]
class Response(io.BytesIO):
    def __init__(self,b,headers=None):super().__init__(b);self.headers=headers or {};self.status=200
def wire(obj):return json.dumps(obj).encode()
class ImageEndpoint:
    def __init__(self,p):
        self.p=p;self.epoch=1;self.present=True;self.calls=[];self.sector_reads=0;self.swap_after_file=False;self.id='r42-synthetic-image'
    def __call__(self,req,timeout=0):
        u=urllib.parse.urlsplit(req.full_url);method=req.get_method();route=u.path
        self.calls.append((method,route))
        if (method,route)==('POST','/api/session'):
            assert json.loads(req.data)=={'code':'012345'}
            return Response(wire({'token':'a'*32,'api_version':1}))
        assert method=='GET' and req.get_header('X-chromagic-token')=='a'*32
        if route=='/api/media':
            return Response(wire({'backend':KAICO,'media_id':self.id,'epoch':self.epoch,'read_only':True,'present':self.present,'qualification':'fixture'}))
        if req.get_header(MEDIA_ID.capitalize())!=self.id or req.get_header(MEDIA_EPOCH.capitalize())!=str(self.epoch) or not self.present:
            raise Refused('fixture media changed')
        rel=urllib.parse.parse_qs(u.query)['path'][0][1:];hdr={MEDIA_ID:self.id,MEDIA_EPOCH:str(self.epoch)}
        with ImageReader(self.p) as r:
            if not r.mount():raise Refused('image mount rejected')
            if '/' in rel or rel=='GB':
                folder,_,name=rel.partition('/')
                if folder!='GB' or not r.enter(b'GB         '):raise Refused('unavailable folder')
            else:name=rel
            if route=='/api/list':
                rows=[{'name':n,'directory':False,'size':s} for n,s,c in r.rows()]
                if not rel and r.enter(b'GB         '):rows.append({'name':'GB','directory':True,'size':0})
                body=b''.join(wire(row)+b'\n' for row in rows)
            elif route in ('/api/file','/api/checksum'):
                data=r.read(name)
                body=data if route=='/api/file' else wire({'crc32':f'{zlib.crc32(data):08x}','bytes':len(data)})
            else:raise Refused('unknown route')
            self.sector_reads+=len(r.calls)
        if route=='/api/file' and self.swap_after_file:self.epoch+=1
        return Response(body,hdr)
def main():
    rec=[]
    with tempfile.TemporaryDirectory(prefix='r42-endpoint-') as tmp:
        p=Path(tmp)/'good.img';build(p);ep=ImageEndpoint(p)
        client=FixtureReadOnlyClient(source,ep,KAICO)
        rows=client.list_directory();assert rows==[('ALPHA.GB',False,32768),('Pixsel Lab Demo.gbc',False,32768),('GB',True,0)]
        folder=client.list_directory('GB');assert folder==[('MILO.GBC',False,32769)]
        rec.append({'case':'root_and_GB_folder','rows':rows,'folder':folder})
        for name in ('Pixsel Lab Demo.gbc','GB/MILO.GBC'):
            data=client.read_rom(name);assert data==PAYLOADS[name.split('/')[-1]]
            rec.append({'case':'full_readback','name':name,'size':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        ep.present=False
        try:client.list_directory()
        except Refused:rec.append({'case':'absent_fixture_refused'})
        else:raise AssertionError('absent accepted')
        ep.present=True;ep.swap_after_file=True
        try:client.read_rom('ALPHA.GB')
        except Refused:rec.append({'case':'epoch_change_during_read_refused'})
        else:raise AssertionError('changed epoch accepted')
        assert all(x[0]=='GET' or x==('POST','/api/session') for x in ep.calls)
        print(json.dumps({'cases':len(rec),'records':rec,'calls':len(ep.calls),'sector_reads':ep.sector_reads,'real_network':False,'physical_io':False},indent=2))
if __name__=='__main__':main()
