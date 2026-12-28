#!/usr/bin/env python3
"""Reuse pinned R16 source and synthetic metadata; no physical media."""
import sys,pathlib,shutil,re
src=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(src));import r16_catalogue as r
r.verify_pins();r.fixtures(pathlib.Path('fixtures.h'))
shutil.copytree(src/'upstream/txt','pff',dirs_exist_ok=True)
for n in ['src/pff.c','include/pff.h']:
 p=pathlib.Path('pff')/n;p.write_bytes(p.read_bytes().replace(b'#pragma bank 255',b'/* unbanked */').replace(b' BANKED',b''))
p=pathlib.Path('pff/include/pffconf.h');b=p.read_bytes()
for n in [b'PF_USE_READ',b'PF_USE_LSEEK']:
 b,k=re.subn(rb'(#define '+n+rb' +)1',rb'\g<1>0',b);assert k==1
p.write_bytes(b)
p=pathlib.Path('shim/gbdk');p.mkdir(parents=True,exist_ok=True);(p/'platform.h').write_text('#define BANKED\n')
