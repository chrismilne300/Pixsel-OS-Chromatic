"""Exact upstream WifiTarget/Target methods against in-memory HTTP, no device."""
import array, struct, ast, hashlib, io, json, re, sys, urllib.error, urllib.parse, urllib.request, zlib
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes();pin='4fc52915ef4a624667d9b08b0eb717f54f165163'
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin
classes={'Target','WifiTarget','WifiError','SaveStorageUnavailable'}
constants={'WIFI_SPEED','LIST_TIMEOUT','WIDTH','HEIGHT','FPS','SECONDS','FRAME_BYTES','COVER_HEADER'}
nodes=[n for n in ast.parse(raw.decode()).body if (isinstance(n,ast.ClassDef) and n.name in classes) or (isinstance(n,ast.FunctionDef) and n.name in ('cover_bytes','opaque')) or (isinstance(n,ast.Assign) and {x.id for t in n.targets for x in ast.walk(t) if isinstance(x,ast.Name)} <= constants)]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned beta40 library.py','exec'),globals())
docs='192.0.2.1';folders={'/'};files={};calls=[];checks=[];bad_checksum=False
def check(n,ok):
    assert ok,n
    checks.append(n)
def j(x):return io.BytesIO(json.dumps(x).encode())
def err(req,code,msg):raise urllib.error.HTTPError(req.full_url,code,msg,{},j({'error':msg}))
def parent(p):return p.rsplit('/',1)[0] or '/'
def fake(req,timeout=0):
    u=urllib.parse.urlsplit(req.full_url);method=req.get_method();path=urllib.parse.parse_qs(u.query).get('path',[''])[0]
    assert u.netloc==docs
    calls.append((method,u.path,path))
    if (method,u.path)==('POST','/api/session'):
        assert json.loads(req.data)=={'code':'012345'}
        return j({'token':'fixture-token','api_version':1})
    assert req.get_header('X-chromagic-token')=='fixture-token' and path.startswith('/')
    if (method,u.path)==('GET','/api/list'):
        if path not in folders:err(req,404,'missing')
        rows=[{'name':p.rsplit('/',1)[-1],'directory':True,'size':0} for p in sorted(folders-{'/'}) if parent(p)==path]
        rows.extend({'name':p.rsplit('/',1)[-1],'directory':False,'size':len(v)} for p,v in files.items() if parent(p)==path)
        return io.BytesIO((''.join(json.dumps(row)+'\n' for row in rows)).encode())
    if (method,u.path)==('POST','/api/folder'):
        assert parent(path) in folders
        folders.add(path);return j({})
    if (method,u.path)==('PUT','/api/file'):
        assert parent(path) in folders
        if path.lower() in {p.lower() for p in files}:err(req,409,'exists')
        files[path]=bytes(req.data);return j({})
    if (method,u.path)==('GET','/api/file'):return io.BytesIO(files[path])
    if (method,u.path)==('GET','/api/checksum'):return j({'crc32':'%08x'%(zlib.crc32(files[path])^bad_checksum),'bytes':len(files[path])})
    raise AssertionError((method,u.path,path))
original=urllib.request.urlopen;urllib.request.urlopen=fake
try:
    client=WifiTarget(docs,'012345')
    title='Pixsel Demo (Custom).gb'
    path='CHROMAGIC/BACKUPS/GB/'+title
    art='CHROMAGIC/ART/GB/'+title+'.cma'
    rom=bytes(range(256))*128 # synthetic bytes, not playable ROM
    from PIL import Image
    buf=io.BytesIO(); Image.new('RGBA',(128,92),(255,0,0,255)).save(buf,format='PNG')
    picture=cover_bytes(buf.getvalue()) # exact pinned converter, synthetic original image
    client.write(path,rom);check('custom title transferred',files['/'+path]==rom)
    client.write(art,picture);check('associated art path transferred',files['/'+art]==picture)
    check('game CRC verified after simulated upload',client.read(path)==rom)
    check('art CRC verified after simulated upload',client.read(art)==picture)
    writes=len([c for c in calls if c[0]=='PUT'])
    try:client.write(path,b'new')
    except FileExistsError:check('cached duplicate blocked',len([c for c in calls if c[0]=='PUT'])==writes and files['/'+path]==rom)
    else:raise AssertionError('overwrite allowed')
    try:client.write('CHROMAGIC/BACKUPS/GB/'+title.lower(),b'new')
    except FileExistsError:check('case-insensitive duplicate blocked',files['/'+path]==rom)
    else:raise AssertionError('case collision allowed')
    client._listings['CHROMAGIC/BACKUPS/GB']=[]
    try:client.put(path,b'new')
    except FileExistsError:check('simulated server 409 mapped to FileExistsError',files['/'+path]==rom)
    else:raise AssertionError('race overwrite')
    bad_checksum=True
    try:client.read(path)
    except IOError:check('CRC mismatch refused',True)
    else:raise AssertionError('CRC mismatch accepted')
finally:urllib.request.urlopen=original
print(json.dumps({'upstream_blob':pin,'cases':len(checks),'checks':checks,'requests':calls,'mock_file_count':len(files),'mock_payload_bytes':sum(map(len,files.values())),'real_network_calls':0,'physical_io':False},indent=2))
