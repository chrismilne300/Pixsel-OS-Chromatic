"""Offline beta40 reuse checks. Exact upstream AST definitions, synthetic PNGs and
an isolated temporary folder; no physical devices, artwork downloads or ROMs."""
import array, ast, hashlib, io, json, os, re, struct, sys, tempfile, zlib
from pathlib import Path
from PIL import Image
import PIL
source=Path(sys.argv[1]).read_bytes()
pin='4fc52915ef4a624667d9b08b0eb717f54f165163'
assert hashlib.sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest()==pin
wanted={'Target','FolderTarget','SaveStorageUnavailable','system_of','mirror','rom_crcs','cover_bytes','opaque'}
constants={'GAMES','ART','VIDEO','CHEATS','EXTENSIONS','WIDTH','HEIGHT','FPS','SECONDS','FRAME_BYTES','COVER_HEADER','VIDEO_HEADER','COVER_BYTES','VIDEO_BYTES'}
nodes=[]
for n in ast.parse(source.decode()).body:
    if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in wanted:nodes.append(n)
    elif isinstance(n,ast.Assign) and {x.id for t in n.targets for x in ast.walk(t) if isinstance(x,ast.Name)} <= constants:nodes.append(n)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned upstream library.py','exec'),globals())
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def png(w,h,color):
    b=io.BytesIO();Image.new('RGBA',(w,h),color).save(b,format='PNG');return b.getvalue()
def pix(data,x,y):return struct.unpack_from('<H',data,len(COVER_HEADER)+(y*128+x)*2)[0]
data=cover_bytes(png(128,92,(255,0,0,255)))
check('CMAR header exact',struct.unpack('<4sBBHHHI',data[:16])==(b'CMAR',2,1,128,92,0,23552))
check('CMAR payload exact size',len(data)==23568)
check('RGB565 red',pix(data,63,45)==0xf800)
check('RGB565 green',pix(cover_bytes(png(128,92,(0,255,0,255))),0,0)==0x07e0)
check('RGB565 blue',pix(cover_bytes(png(128,92,(0,0,255,255))),0,0)==0x001f)
magenta=cover_bytes(png(128,92,(255,0,255,255)))
check('reserved transparent key avoided',pix(magenta,0,0)==0xf81e and b'\x1f\xf8' not in magenta[16:])
check('fully transparent art composites black',pix(cover_bytes(png(128,92,(255,0,0,0))),0,0)==0)
letter=cover_bytes(png(92,92,(255,255,255,255)))
check('aspect ratio black pillarbox',pix(letter,0,45)==0 and pix(letter,18,45)==0xffff and pix(letter,127,45)==0)
check('deterministic encoding',cover_bytes(png(128,92,(255,0,0,255)))==data)
# Only synthetic byte arrays. CGB flag is routing hint, not ROM validation.
gb=bytes(0x150);gbc=bytearray(gb);gbc[0x143]=0xc0
check('GB route',system_of('Homebrew.gb',gb)=='GB')
check('CGB-only .gb route',system_of('Homebrew.gb',gbc)=='GBC')
check('GBC suffix case-insensitive',system_of('Homebrew.GBC',gb)=='GBC')
check('unrecognized extension excluded',system_of('Homebrew.txt',gb) is None)
# Name is explicitly validated before passing to the generic upstream writer.
def name_for(title,extension):
    if extension not in ('.gb','.gbc') or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _()-]{0,26}',title):
        raise ValueError('unsupported staging name')
    if title.endswith(' ') or title.upper() in ('CON','PRN','AUX','NUL',*(f'COM{x}' for x in range(1,10)),*(f'LPT{x}' for x in range(1,10))):
        raise ValueError('reserved or ambiguous name')
    return title+extension
for t in ('../escape','dir/file','CON','AUX',' trailing','trailing ','A'*28,'bad\\name','bad:name','a\n'):
    try:name_for(t,'.gb')
    except ValueError:check('reject '+repr(t),True)
    else:raise AssertionError(t)
name=name_for('Pixsel Demo (Custom)','.gb')
with tempfile.TemporaryDirectory(prefix='pxr41-fixture-') as tmp:
    target=FolderTarget(tmp)
    path=f'{GAMES}/GB/{name}'
    art=mirror(path,ART,'.cma')
    target.write(path,gb)
    target.write(art,data)
    check('custom filename preserved',target.read(path)==gb and target.find(path)==path)
    check('cover mirror uses complete custom filename',art==f'{ART}/GB/{name}.cma' and target.read(art)==data)
    check('CRC fixture readback',target.crc(path)==[(zlib.crc32(gb),len(gb))])
    try:target.write(path,b'alt')
    except FileExistsError:check('no exact-name overwrite',target.read(path)==gb)
    else:raise AssertionError('overwrite')
    # On a case-sensitive local filesystem FolderTarget alone can permit case collisions;
    # enforce a FAT-equivalent check with inherited cached listing before new stages.
    check('casefold lookup finds existing title',target.find(path.upper().replace('CHROMAGIC/BACKUPS/GB','CHROMAGIC/BACKUPS/GB'))==path)
    check('temporary artifact cleared',not list(Path(tmp).rglob('*.mt-tmp')))
print(json.dumps({'upstream_commit':'9dc18ecb9a589351354b14075f31cc36bcf046de','blob':pin,'pillow':PIL.__version__,'cases':len(checks),'checks':checks,'synthetic_input':True,'physical_io':False,'art_bytes':len(data),'art_sha256':hashlib.sha256(data).hexdigest()},indent=2))
