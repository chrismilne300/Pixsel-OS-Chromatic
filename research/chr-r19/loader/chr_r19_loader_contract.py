#!/usr/bin/env python3
"""Exact archive, offline static assertions. No vendor execution or device access."""
import argparse,json,sys
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from collections import deque
def main():
 p=argparse.ArgumentParser();p.add_argument("archive",type=Path);p.add_argument("helpers",type=Path);a=p.parse_args()
 sys.path.insert(0,str(a.helpers.resolve()))
 import chr_r08_kaico_cfg as c
 from chr_r07_kaico_static import ARCHIVE_SHA,OS_SHA
 assert c.gitblob((a.helpers/'chr_r07_kaico_static.py').read_bytes())=='34561e56565d34c5cb30721948e26c228b38bdbe'
 assert c.gitblob((a.helpers/'chr_r08_kaico_cfg.py').read_bytes())=='292aad53a7954515574c2e275bad255635232e5c'
 table=(a.helpers/'Opcodes.json').read_bytes();assert c.gitblob(table)=='6d5e4f309252ce6fa6b0716738ffdd5a1501747d'
 d=json.loads(table)['unprefixed'];lens=[d[f'0x{i:02X}']['bytes'] for i in range(256)];lens[203]=2;c.tests(lens)
 assert sha256(a.archive.read_bytes()).hexdigest()==ARCHIVE_SHA
 with ZipFile(a.archive) as z:b=z.read('EDGB/GBOS.GB')
 assert len(b)==32768 and sha256(b).hexdigest()==OS_SHA
 seen,con,_,_=c.walk(b,lens);assert len(seen)==19057 and not con
 def expect(pc,data,aligned=True):
  assert (not aligned or pc in seen) and b[pc:pc+len(data)]==data,f'{pc:04X}'
 def ins(pc,op,arg=None):
  assert pc in seen and b[pc]==op,f'{pc:04X}'
  if arg is not None:assert int.from_bytes(b[pc+1:pc+lens[op]],'little')==arg,f'{pc:04X}'
 def branch(pc,op,dst):
  ins(pc,op)
  target=(pc+2+int.from_bytes(b[pc+1:pc+2],'little',signed=True)) if op in c.JR else int.from_bytes(b[pc+1:pc+3],'little')
  assert target==dst,f'{pc:04X}'
 for pc,dst in [(0x0100,0x0280),(0x0297,0x08E5),(0x0267,0x029A),(0x02C7,0x08E5)]:branch(pc,0xc3,dst)
 for pc,dst in [(0x08E6,0x490A),(0x490B,0x0216),(0x493F,0x0BD2),(0x494D,0x10E1),(0x4986,0x4A00),(0x4A0F,0x2246),(0x4A38,0x0246),(0x4A48,0x1F87),(0x4A5F,0x0267),(0x2267,0x22F8),(0x2082,0x0E5F),(0x204A,0x0F1E)]:branch(pc,0xcd,dst)
 ins(0x4968,0x21,0x0201);branch(0x496D,0x20,0x499E);ins(0x4972,0x11,0x49EE);expect(0x49EE,b'OS loading...\0',False)
 ins(0x4A01,0x11,0x4A67);expect(0x4A67,b'/EDGB/GBOS    GB\0',False)
 ins(0x4A04,0x21,0);ins(0x4A07,0xe5);expect(0x2275,bytes((0xf8,13,0x3a,0xb6)));branch(0x2279,0x20,0x2280);ins(0x227B,0x1e,0xf0)
 ins(0x4A18,0xd6,0xf0);branch(0x4A1A,0x20,0x4A1F);ins(0x4A1C,0x5f);branch(0x4A1D,0x18,0x4A64)
 branch(0x4A23,0x28,0x4A28);branch(0x4A26,0x18,0x4A64)
 ins(0x4A2A,0x36,0);ins(0x4A31,0x21,8);expect(0x4A3C,bytes((0x3e,1,0xf5,0x33)))
 ins(0x4A40,0x21,8);ins(0x4A43,0xe5);ins(0x4A44,0x21,0xa000);ins(0x4A47,0xe5)
 branch(0x4A52,0x28,0x4A57);branch(0x4A55,0x18,0x4A64)
 ins(0x4A59,0x34);ins(0x4A5B,0xd6,8);branch(0x4A5D,0x38,0x4A2C)
 # Track stack deltas on every static path to argument dispatch. No ROM execution.
 root,target=0x1f87,0x2033;todo=deque([(root,0)]);visited=set();results=set();nodes=0
 while todo:
  pc,sp=todo.popleft()
  if (pc,sp) in visited:continue
  visited.add((pc,sp));assert -64<=sp<=16
  if pc==target:results.add(sp);continue
  if not root<=pc<target:continue
  assert pc in seen
  op=b[pc];n=lens[op];nxt=pc+n;nodes+=1
  assert op not in c.CALL|c.RST|c.RETC|{0xc9,0xd9,0xe9,0x10,0x76}
  if op in (0xc5,0xd5,0xe5,0xf5):sp-=2
  elif op in (0xc1,0xd1,0xe1,0xf1):sp+=2
  elif op==0x33:sp+=1
  elif op==0x3b:sp-=1
  elif op==0xe8:sp+=int.from_bytes(b[pc+1:pc+2],'little',signed=True)
  if op in c.JP|c.JR:
   dst=nxt+int.from_bytes(b[pc+1:pc+2],'little',signed=True) if op in c.JR else int.from_bytes(b[pc+1:pc+3],'little')
   todo.append((dst,sp))
   if op in (0xc3,0x18):continue
  todo.append((nxt,sp))
 assert results=={-15};ins(0x2033,0xf8,21);expect(0x2035,bytes((0x7e,0xb7)));branch(0x2037,0xc2,0x2072)
 ins(0x029F,0x21,0x0216);ins(0x02A2,0x11,0xa216);ins(0x02A5,0x0e,8)
 expect(0x02AC,bytes((0x1a,0x22,0x1c)));branch(0x02AF,0x20,0x02AC);ins(0x02B3,0xfe,0xb0);branch(0x02B5,0x20,0x02AC)
 ins(0x02B7,0x11,0xa000);ins(0x02BB,0xfe,0x10);branch(0x02BD,0x20,0x02A7)
 ins(0x02BF,0x3e,1);ins(0x02C1,0xea,0x0201)
 stage=8*8*512;overlay=0x1000-0x216+7*0x1000;assert stage==0x8000 and overlay==0x8000-0x216
 pure=c.walk(b,lens,root=0x22f8)[0];generic=c.walk(b,lens,root=0x2246)[0]
 assert 0x1055 not in pure and 0x1055 in generic
 print(json.dumps(dict(archive_sha256=ARCHIVE_SHA,vendor_rom_sha256=OS_SHA,aligned_instruction_starts=len(seen),loader_path='0216..7FFF overlay; re-entry 08E5',file_lookup_rom_offset='4A67',file_lookup_shape='slash path, padded basename, no dot in internal name',open_f0_normalized_without_loading=True,stage_bank_iterations=8,stage_sectors_per_bank=8,staged_bytes=stage,retained_code_prefix_bytes=0x216,overlay_bytes=overlay,entry_after_activation='08E5',reentry_marker_cpu_address='0201',stage_generic_read_stack_deltas=sorted(results),stage_generic_read_stack_nodes=nodes,stage_branch='ordinary buffer route',pure_lookup_static_starts=len(pure),generic_open_static_starts=len(generic),generic_open_reaches_sd_write_root=True,safe_hardware_loading_qualified=False,physical_ram_vs_flash_unknown=True,device_actions=0),sort_keys=True,indent=2))
if __name__=='__main__':main()
