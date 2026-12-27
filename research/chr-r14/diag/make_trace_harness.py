#!/usr/bin/env python3
"""Generate a derived A21 harness with SameBoy CPU bus write tracing.
Original harness remains byte-identical. Trace includes custom bootstrap.
"""
from pathlib import Path
p=Path(__file__).parent/'reused/source_a21/test_sameboy.py'
s=p.read_text()
s=s.replace("import sys, ctypes", "from collections import Counter\nimport sys, ctypes")
s=s.replace("is_cgb=f(", "write_t=c.CFUNCTYPE(c.c_bool,P,c.c_uint16,c.c_uint8)\nwrite_set=f('GB_set_write_memory_callback',None,P,write_t)\nis_cgb=f(")
s=s.replace("out=D/'evidence'", "out=D.parent.parent/'fresh'")
s=s.replace("    assert load(g,str(rom).encode())==0", """    assert load(g,str(rom).encode())==0
    writes=Counter()
    @write_t
    def record_write(_g,address,value):
        writes[address]+=1
        # Trace all CPU writes; do not block any to avoid masking behavior.
        return True
    write_set(g,record_write)""")
s=s.replace("    free(g);dealloc(g)", """    unexpected=[a for a in writes if a<0x8000 or 0xA000<=a<0xC000 or a in (0xFF01,0xFF02)]
    assert not unexpected,unexpected
    allowed_io={0xFF00,0xFF0F,0xFF10,0xFF11,0xFF12,0xFF13,0xFF14,0xFF24,0xFF25,0xFF26,0xFF40,0xFF42,0xFF43,0xFF47,0xFF4C,0xFF4F,0xFF50,0xFF68,0xFF69,0xFFFF}
    bad=[a for a in writes if not (0x8000<=a<0x8150 or 0x9800<=a<0x9C00 or a in (0xC000,0xC001,0xDFEE,0xDFEF) or a in allowed_io)]
    assert not bad,bad
    trace={'origin':'SameBoy memory-write callback, including minimal bootstrap',
           'total_writes':sum(writes.values()), 'unique_addresses':len(writes),
           'cart_write_count':sum(n for a,n in writes.items() if a<0x8000 or 0xA000<=a<0xC000),
           'serial_write_count':sum(n for a,n in writes.items() if a in (0xFF01,0xFF02)),
           'writes_by_address':{f'{a:04X}':n for a,n in sorted(writes.items())}}
    print(model,'BUS TRACE', {k:v for k,v in trace.items() if k!='writes_by_address'},flush=True)
    (out/f'{model}-bus-trace.json').write_text(json.dumps(trace,indent=2)+'\\n')
    free(g);dealloc(g)""")
(p.parent/'test_sameboy_bus_trace.py').write_text(s)
