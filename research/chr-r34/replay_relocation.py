"""Re-run R29 native replay with logical config shadow in private fixture WRAM. No ROM/device output."""
import sys,hashlib
from pathlib import Path
base=Path(sys.argv.pop(1)).resolve()
assert hashlib.sha256(base.read_bytes()).hexdigest()=="e77518343cbc4a2dde31b853233aa377fed379abead9336337663d96e37f1930"
assert hashlib.sha256((base.parent/"adapt.py").read_bytes()).hexdigest()=="786214a71695b1c4874672e61d19bde6312907285094e909f54227ac775efbb9"
s=base.read_text(); sys.path.insert(0,str(base.parent))
assert '--adapted' in sys.argv, 'Use adapted R29 replay'
def replace(old,new):
 global s
 assert s.count(old)==1,old
 s=s.replace(old,new)
replace('patch=adapt(rom)[0] if adapted else {}','''patch=adapt(rom)[0] if adapted else {}
# Only seven literal operand sites in this fixture's allowed transport scope.
for a in (0x3ce,0x3d6,0x3de,0x3e6,0x3ee,0x402,0x410):
 assert bytes(patch.get(a+i,rom[a+i]) for i in (1,2))==bytes.fromhex('1302')
 patch[a+1]=0xf3;patch[a+2]=0xc1
''')
replace('write(g,0xc129,0)','write(g,0xc129,0);write(g,0xc1f3,rom[0x213])')
replace('if a==0x213:return s213','if a==0x213:errors.append(("unexpected old shadow read",hex(r.pc)));return 0')
replace('0xc125<=a<=0xc129 or sp-128<=a<=sp+10','0xc125<=a<=0xc129 or a==0xc1f3 or sp-128<=a<=sp+10')
replace('if a==0x213:s213=v','if a==0x213:errors.append(("unexpected old shadow store",hex(r.pc)))')
exec(compile(s,str(base),'exec'),{'__name__':'__main__','__file__':str(base)})
