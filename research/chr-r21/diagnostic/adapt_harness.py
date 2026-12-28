#!/usr/bin/env python3
"""Use the exact R20 SameBoy harness, adapting only gate observer + assertions.
Generated script is temporary, imports original overlay composer, no binary published."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]).resolve()
raw=(p/'test_overlay.py').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ab7fb96e80a48c629c03ff2f0409e49b9427c77a36c1b82324aee1229dac91de'
assert hashlib.sha256((p/'overlay_fixture.py').read_bytes()).hexdigest()=='83554970028151f3fd6826f95051b0a796bd36d104a0325c1eec20f90490e32e'
s=raw.decode()
s=s.replace('from overlay_fixture import make', 'sys.path.insert(0,'+repr(str(p))+')\nfrom overlay_fixture import make')
a=s.index("        return {'magic':")
b=s.index('\n    def wait_seq',a)
old=s[a:b]
s=s[:a]+old.replace("        return ","        h=",1)+'''
        t=bytes(read(g,0xd080+i) for i in range(18))
        h.update(gate_magic=t[0],stage=t[1],case_index=t[2],status=t[3],probe=int.from_bytes(t[4:6],'little'),catalogue=int.from_bytes(t[6:8],'little'),gate_count=int.from_bytes(t[8:10],'little'),ref=int.from_bytes(t[10:14],'little'),observed=int.from_bytes(t[14:18],'little'))
        return h
'''+s[b:]
a=s.index("    if build=='R20-OVERLAY':")
b=s.index('    cart=sum(',a)
s=s[:a]+'''    expect(stage=0,case_index=0,status=0,gate_magic=0x21,count=0,valid=0)
    shot('selector')
    press(4);expect(stage=1,case_index=0,status=1,probe=0,catalogue=0,count=0,total=0,valid=0,gate_count=1);shot('live-blocked')
    press(7);expect(stage=1,status=1,gate_count=2,count=0,valid=0)
    press(6);expect(stage=0,case_index=0,status=0,count=0)
    press(0);expect(stage=0,case_index=1,status=0)
    press(4);expect(stage=1,case_index=1,status=5,probe=2,catalogue=34,count=4,total=4,valid=1,gate_count=1,ref=0xd14828f1,observed=0xd14828f1);shot('root')
    press(4);expect(detail=1,sel=0,gate_count=1);shot('rom-info')
    press(5);expect(detail=0,sel=0)
    press(3);expect(sel=1);press(3);expect(sel=2)
    press(4);expect(depth=1,path='GB',count=3,sel=0,gate_count=2,status=5,probe=2);shot('gb')
    press(4);expect(depth=2,path='GB/NESTED',count=1,gate_count=3,status=5);shot('nested')
    press(5);expect(depth=1,path='GB',sel=0,count=3,gate_count=4)
    press(5);expect(depth=0,path='',sel=2,count=4,gate_count=5);shot('return')
    press(3);expect(sel=3);press(4)
    expect(depth=1,path='GBC',page=0,count=6,total=12,more=1,sel=0,gate_count=6);shot('gbc-page1')
    press(0);expect(page=1,count=6,total=12,more=0,gate_count=7);shot('gbc-page2')
    press(0,False);expect(page=1,count=6,gate_count=7)
    press(1);expect(page=0,more=1,gate_count=8)
    press(2);expect(sel=5,gate_count=8)
    press(5);expect(depth=0,path='',sel=3,gate_count=9)
    for mode,status,probe,cat,obs,name in (
      (2,2,2,0,0,'pair-drift'),
      (3,3,2,0,0x7c450343,'wrong-reference'),
      (4,2,2,0,0,'read-refused'),
      (5,4,2,0,0xd14828f1,'identity-change'),
      (6,4,2,3,0xd14828f1,'late-read-fail')):
        press(6);expect(stage=0,status=0,count=0,valid=0)
        press(0);expect(stage=0,case_index=mode)
        press(4);expect(stage=1,status=status,case_index=mode,probe=probe,catalogue=cat,observed=obs,gate_count=1,count=0,total=0,valid=0);shot(name)
        press(7);expect(status=status,gate_count=2,count=0,total=0,valid=0)
    press(6);expect(stage=0,case_index=6)
    press(0);expect(stage=0,case_index=0)
    press(4);expect(stage=1,status=1,probe=0,catalogue=0,valid=0,count=0)
''' +s[b:]
s=s.replace("('R20-OVERLAY',)","('R21-FIXTURE-GATE',)")
s=s.replace("all(read(g,i)==0 for i in range(0xd000,0xd04c))","all(read(g,i)==0 for i in range(0xd000,0xd092))")
s=s.replace("'menu-receipt.json'","'gate-native-receipt.json'")
Path('test_native_generated.py').write_text(s)
