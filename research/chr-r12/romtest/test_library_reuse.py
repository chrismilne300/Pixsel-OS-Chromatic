#!/usr/bin/env python3
"""Reuse exact CHR-R06 FAT32 root parser + Magic Trick's pure extension classifier.
Fixture-only; no removable media, hardware API, USB, cart commands, file open
against a real SD, or ROM load/launch. Source paths must be verified test copies.
"""
import argparse, hashlib, json, sys, struct, importlib.util
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('r06',type=Path);p.add_argument('r02',type=Path);p.add_argument('magic',type=Path)
a=p.parse_args()
assert sha(a.r06)=='739a9025a12b897c7646aec5e3c1696e43ec8cf09d763ace401689e0e039c806'
magic=a.magic.read_bytes()
assert hashlib.sha1(b'blob '+str(len(magic)).encode()+b'\0'+magic).hexdigest()=='a8b73c226e589d0bc6b06cafad24b081ebe03839'
assert a.r02.name=='chr_r02_sector_model.py' and sha(a.r02)=='ea4de4badaa48390fcdde8d0c12b0c7e4566dfaf8a29eb1e3bbdc862cd13459d'
# Import only exact pinned R06/R02 fixture code.
sys.path.insert(0,str(a.r02.parent));sys.path.insert(0,str(a.r06.parent))
import chr_r06_fat32_model as fat
assert Path(fat.__file__).resolve()==a.r06.resolve()
# Execute only the exact pure classifier AST node + EXTENSIONS constant
# (no network, file target, download, recursion, or writer code executes).
import ast,os
tree=ast.parse(magic)
selected=[n for n in tree.body if (isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='EXTENSIONS') or (isinstance(n,ast.FunctionDef) and n.name=='system_of')]
assert len(selected)==2
cls={ 'os':os };exec(compile(ast.Module(body=selected,type_ignores=[]),str(a.magic),'exec'),cls)
names=[(b'PIXGB   GB ',32768,False),(b'PIXGBC  GBC',32768,False),(b'PIXSMS  SMS',32768,False),(b'PIXNES  NES',24592,False),(b'CONFIG  SAV',32,False),(b'GAMES      ',0,True)]
for mbr in (True,False):
 capacity,sectors=fat.make_volume(mbr)
 data=(fat.START if mbr else 0)+fat.RESERVED+2*fat.FAT
 original=bytearray(512)
 for i,(alias,size,dir) in enumerate(names):
  assert len(alias)==11
  off=i*32;original[off:off+11]=alias;original[off+11]=0x10 if dir else 0x20
  struct.pack_into('<H',original,off+26,3+i)
  struct.pack_into('<I',original,off+28,size)
 sectors[data]=bytes(original)
 media=fat.FixtureMedia(capacity,sectors)
 rows=fat.root_list(media,'mbr' if mbr else 'superfloppy')
 assert len(rows)==6
 visible=[{'name':x.alias,'size':x.size,'system_candidate':cls['system_of'](x.alias),'content_validated':False,'launch_allowed':False} for x in rows if not x.directory and cls['system_of'](x.alias)]
 assert [x['system_candidate'] for x in visible]==['GB','GBC','SMS','NES']
 assert [x['size'] for x in visible]==[32768,32768,32768,24592]
 assert len(media.reads)==(5 if mbr else 4)
 assert all(lba in sectors for lba in media.reads)
 print(json.dumps({'fixture':'MBR' if mbr else 'superfloppy','all_entries':len(rows),'visible_candidates':visible,'read_pairs':len(media.reads),'device_access':False,'writes':0}))
print('R02 source SHA256',sha(a.r02));print('PASS fixture-only root listing with reused pure type classifier')
