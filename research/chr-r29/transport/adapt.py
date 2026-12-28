"""Port exact R25/R28 helpers to callback-only R29 capture, no ROM output."""
from pathlib import Path
import hashlib,re
def sha(b):return hashlib.sha256(b).hexdigest()
here=Path(__file__).parent
def exact(p,d):
 b=(here/p).read_bytes();assert sha(b)==d,(p,sha(b));return b.decode()
def adapt(rom):
 x=exact('chr-r24/full_command_replay.py','496ba523354e87e1ffefe01438e831a616ab1f775ba32411de362aa455856f1d')
 y=exact('r25/fast/fast_command_replay.py','0df04c7cc4a6ea65bc900022e182e37c662b2abbac709f72f878086711ec2ced')
 z=exact('chr-r23/compact_replay.py','3049a106f95055889dca108d113480c88f0d00611e60c507eb5833f07a7d1d3b')
 ns={};exec(x[x.index('class A:'):x.index('def compact_tail')],ns)
 fn=y[y.index('def compact_fast():'):y.index('tail,labels=compact_fast()')]
 fn=fn.replace('q=A(0x0b0f)','q=A(0x0f54)').replace('0x0bd2-0x0b0f','0x1017-0x0f54')
 exec(fn,ns);fast,labels=ns['compact_fast']();assert len(fast)==104
 H=bytes.fromhex;f={}
 def put(a,s):f.update((a+i,v) for i,v in enumerate(H(s) if isinstance(s,str) else s))
 def branch(a,b,opcode=0xcd):put(a,bytes([opcode])+b.to_bytes(2,'little'))
 def source_var(name):
  m=re.search(r'^ '+name+r'=H\("([A-Fa-f0-9 ]+)"\)',z,re.M);assert m,name
  return H(m.group(1))
 for k,a in [('guard',0x7000),('token',0x7010),('ready',0x7020),('tail',0x7038)]:put(a,source_var(k))
 assert rom[0x42b]==0xc1 and rom[0x436:0x439]==H('CD FD 03') and rom[0x43f:0x442]==H('CD 17 04')
 assert rom[0x3f5:0x3fd]==H('FA 00 BF E6 40 28 F9 C9')
 assert rom[0x12ac:0x12af]==H('CD 01 14') and rom[0x133a:0x133d]==H('CD 25 02')
 put(0x42b,'37');branch(0x436,0x7000);branch(0x43f,0x7010);branch(0x3f5,0x7020,0xc3);branch(0x3b7,0x7038,0xc3);put(0x0f54,fast)
 # Prior R28 stop wrapper with actual cursor and stop routine.
 p=bytearray(H('2125c12aa623a623a63c28111e00cd01147bb7200bCDF50330061eff7bb737c91e00afc9'))
 assert len(p)==36 and p[10]==0x28 and p[19]==0x20 and p[24]==0x30
 p[11]=32-12;p[20]=28-21;p[25]=34-26
 put(0x7040,p)
 # Original cleanup mapped to R29 actual caller.
 put(0x7068,'CD4070C8E1C1C33F13');branch(0x12ac,0x7068)
 put(0x7074,'CD2502C32D14');branch(0x133a,0x7074)
 return f,labels
