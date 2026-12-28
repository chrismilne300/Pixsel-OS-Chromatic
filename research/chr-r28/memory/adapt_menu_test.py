"""Adapt pinned R19 native UI test minimally for R28 CGB paired direct provider."""
from pathlib import Path
import hashlib
p=Path('r19-menu/test_menu.py')
raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='bd1f355f8f2e9f6dbc369433fe7de51f55ff67fb2711a87c517129486592d46c'
s=raw.decode()
def rep(old,new):
 global s
 assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
rep("    writes=Counter()","    writes=Counter();dmas=Counter()")
rep("        writes[address]+=1;return True","        writes[address]+=1\n        if address==0xff46:dmas[value]+=1\n        return not(address<0x8000 or 0xa000<=address<0xc000 or address in (0xff01,0xff02))")
rep("        code+=bytes([0x3E,4,0xE0,0x4C])","        code+=bytes([0xAF,0xE0,0x4C])")
rep("    boot[0xFC:0x100]=bytes([0x3E,1,0xE0,0x50])","    boot[0xFC:0x100]=bytes([0x3E,0x11,0xE0,0x50])")
rep("    assert cart==serial==0,(cart,serial)","""    assert cart==serial==0,(cart,serial)
    direct=f('GB_get_direct_access',P,P,c.c_int,c.POINTER(c.c_size_t),c.POINTER(c.c_uint16))
    n=c.c_size_t();bank=c.c_uint16()
    rp=direct(g,1,c.byref(n),c.byref(bank));assert n.value>=8192
    ram=c.string_at(rp,n.value)
    op=direct(g,7,c.byref(n),c.byref(bank));assert n.value>=160
    oam=c.string_at(op,160)
    assert all(ram[i]==(i*37+0x5b)&255 for i in range(256) if i not in (0x20,0x21))
    assert ram[0x20:0x22]==bytes((1,0))
    assert ram[0x7ff]==0xa7 and ram[0x8a0]==0x7a
    assert dmas[0xc8]>0 and not dmas[0xc0] and oam==ram[0x800:0x8a0],(dmas,oam[:8],ram[0x800:0x808])
    assert f('GB_is_cgb_in_cgb_mode',c.c_bool,P)(g)
    raw=int.from_bytes(ram[0x355:0x357],'little');pairs=int.from_bytes(ram[0x357:0x359],'little')
    assert raw==pairs*2 and raw<=1024 and ram[0x35d]==0
    result['memory_audit']=dict(shadow_oam='C800-C89F',dma_base_c800=dmas[0xc8],dma_base_c000=dmas[0xc0],workspace_changed_bytes=0,fixture_selectors=ram[0x20:0x22].hex(),actual_hardware_oam_bytes_equal=160,r27_raw=raw,r27_pairs=pairs,sticky=ram[0x35d],physical_access=False)""")
rep("for build in ('PXR19F','PXR19B'):\n    for model,num in [('dmg',2),('cgb',0x205)]:verify(build,model,num)","verify('PXR19F','cgb',0x205)")
Path('test_menu_adapted.py').write_text(s)
