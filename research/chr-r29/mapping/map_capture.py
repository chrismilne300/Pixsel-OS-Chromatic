#!/usr/bin/env python3
"""Offline comparison only: no cart/serial/device I/O and no ROM output.
Args: owner reference archive, unverified capture, supplied translation C.
"""
import argparse, hashlib, json, pathlib, re, zipfile
P=argparse.ArgumentParser()
P.add_argument('reference_archive',type=pathlib.Path)
P.add_argument('capture',type=pathlib.Path)
P.add_argument('translation',type=pathlib.Path)
args=P.parse_args()
def sha(b):return hashlib.sha256(b).hexdigest()
archive=args.reference_archive.read_bytes()
assert sha(archive)=='c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455'
with zipfile.ZipFile(args.reference_archive) as f:a=f.read('EDGB/GBOS.GB')
assert sha(a)=='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
b=args.capture.read_bytes();assert sha(b)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
assert len(a)==len(b)==32768
c=args.translation.read_bytes();ct=c.decode('ascii')
def equal(label,ra,rb,n):
 assert a[ra:ra+n]==b[rb:rb+n],label
 return dict(label=label,reference=f'{ra:04X}',capture=f'{rb:04X}',length=n,changed_operands=0,normalized_match=True,sha256=sha(b[rb:rb+n]))
def reloc(label,ra,rb,n,fix):
 x=bytearray(a[ra:ra+n])
 for ad,old,new in fix:
  k=ad-ra
  assert x[k:k+2]==old.to_bytes(2,'little')
  x[k:k+2]=new.to_bytes(2,'little')
 assert x==b[rb:rb+n],label
 return dict(label=label,reference=f'{ra:04X}',capture=f'{rb:04X}',length=n,changed_operands=len(fix),normalized_match=True,sha256=sha(b[rb:rb+n]),fixups=[dict(address=f'{ad:04X}',old=f'{old:04X}',new=f'{new:04X}') for ad,old,new in fix])
r=[]
r.append(equal('lower transport helpers',0x219,0x219,0x22e-0x219))
r.append(equal('lower transport block',0x3b7,0x3b7,0x452-0x3b7))
r.append(equal('general command',0xb0f,0xf54,0xbd2-0xb0f))
r.append(reloc('start helper',0xe22,0x1246,0xe5f-0xe22,[(0xe4e,0xb0f,0xf54)]))
r.append(reloc('multi-sector caller',0xe5f,0x1283,0xf1e-0xe5f,[(0xe67,0xc001,0xc125),(0xe70,0xc002,0xc126),(0xe79,0xc003,0xc127),(0xe82,0xc004,0xc128),(0xe89,0xfdd,0x1401),(0xe9a,0xe22,0x1246),(0xea6,0xf1b,0x133f),(0xead,0xc001,0xc125),(0xec0,0xf1b,0x133f),(0xed4,0xc002,0xc126),(0xee4,0xc002,0xc126),(0xee9,0xc004,0xc128),(0xef9,0xc004,0xc128)]))
r.append(reloc('stream stop',0xfdd,0x1401,0x1018-0xfdd,[(0xfde,0xc001,0xc125),(0x1005,0xb0f,0xf54),(0x100a,0xc001,0xc125)]))
# Verify independent textual annotations, not execute the supplied C.
anchors={'03f5':'gb_read8(ctx, GB_ERAM_BASE + 0x1f00)','03f8':'gb_and8(ctx, 0x40)','03fa':'gbrt_timed_jump(ctx, 0x3f5, 12)','0f56':'gbrt_timed_call(ctx, 0x222, 0xf59)','1289':'','1401':'','1017':''}
annot=[]
for addr,expr in anchors.items():
 matches=re.findall(r'/\* '+addr+r' \*/([^\n]*)',ct)
 if not matches: 
  if expr:raise AssertionError(addr)
  continue
 if expr: assert any(expr in m for m in matches) or expr in ct[ct.index('/* '+addr+' */'):ct.index('/* '+addr+' */')+400],addr
 annot.append(dict(pc=addr,statement_count=len(matches),semantic_check=bool(expr)))
# Explicit native immediate instruction targets and WRAM set.
for pc,word in [(0x101a,0xc129),(0x1027,0x1401),(0x1044,0x14ba),(0x105f,0x0dbb),(0x12ad,0x1401),(0x1429,0xf54)]:
 assert int.from_bytes(b[pc:pc+2],'little')==word,(hex(pc),hex(word),b[pc:pc+2].hex())
print(json.dumps(dict(status='UNVERIFIED_CAPTURE_FROM_FAILED_PLAYBACK_BACKUP_OWNER_CONFIRMED',archive_sha256=sha(archive),reference_rom_sha256=sha(a),capture_sha256=sha(b),translation_sha256=sha(c),translation_bytes=len(c),translation_kind='gbrecomp generated C (GBContext runtime), not original firmware source; inspected not executed',file_bytes=len(b),different_offsets=sum(x!=y for x,y in zip(a,b)),same_header=a[0x100:0x150]==b[0x100:0x150],ranges=r,c_anchors=annot,registers=dict(cursor='C125–C128',mode='C129',sdhc='0203',ready='BF00 bit 6',data='BE00',config='BF80',ready_helper='03F5',token_helper='0417',init='1017',init_command='0DBB',init_reset='14BA'),known_hazards=['R28 C100 data allocation now conflicts with live native cursor C125–C129','native ready poll is unbounded','native caller ignores stop failure','actual cartridge entry mode, cold capture consistency, bus map and real CRC remain unqualified','R25 archived-overlay placement must not be reused against capture'],physical_access=False,physical_writes=False,exported_rom=False),indent=2))
