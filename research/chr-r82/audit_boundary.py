#!/usr/bin/env python3
"""Conservative top-level bit-graph, offline on actual R09 Verilog netlist.
Treat every hierarchical instance as a black box with ALL inputs and inouts
tainting ALL outputs and inouts, including clocks, resets and sequential state.
This overapproximates digital signal paths, not board or analog coupling.
"""
import collections, hashlib, json, re, sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ade90bbf0c295ab5a33ff964bf3130282d3a459df8ca6183c39bbdebcb9979c4', 'not the R78 owner netlist'
s=raw.decode().replace('\r\n','\n')
mods={x[1]:x[0] for x in re.finditer(r'^module (\S+)\s+\(.*?^endmodule[^\n]*',s,re.M|re.S)}
assert len(mods)==82
top=mods['top']
decl_re=r'^(input|output|inout|wire)\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;'
def declarations(m):
    return {n:(d,tuple(f'{n}[{i}]' for i in range(int(h),int(l)-1,-1)) if h else (n,)) for d,h,l,n in re.findall(decl_re,m,re.M)}
decl=declarations(top)
assert len(decl)==len(re.findall(r'^(?:input|output|inout|wire)\b',top,re.M))
assert not re.search(r'^\s*assign\b',top,re.M)
all_bits={b for d,bs in decl.values() for b in bs}
def expand(x):
    if x in decl:return decl[x][1]
    m=re.fullmatch(r'(\w+)\[(\d+)(?::(\d+))?\]',x)
    assert m,x
    n,h,l=m.groups(); l=int(l if l is not None else h); h=int(h)
    v=tuple(f'{n}[{i}]' for i in range(h,l-1,-1))
    assert v and set(v)<=all_bits,x
    return v
# Explicit direction maps for every top-level primitive (no guessed fallback).
prim={
'OBUF':('I','O',''), 'IBUF':('I','O',''), 'TBUF':('I OEN','O',''),
'IOBUF':('I OEN','O','IO'),
'DFFCE':('D CE CLK CLEAR','Q',''), 'DFFRE':('D CE CLK RESET','Q',''),
'DFFPE':('D CE CLK PRESET','Q',''), 'DFFSE':('D CE CLK SET','Q',''),
'LUT4':('I0 I1 I2 I3','F',''), 'LUT3':('I0 I1 I2','F',''), 'LUT2':('I0 I1','F',''),
'ALU':('CIN I0 I1 I3','COUT SUM',''), 'INV':('I','O',''),
'VCC':('','V',''), 'GND':('','G',''), 'GSR':('GSRI','','')
}
ir=re.compile(r'^  (\w+) (\S+) \(\n(.*?)^\);',re.M|re.S)
pr=re.compile(r'\.(\w+)\(\s*([^()]+?)\s*\)')
instances=ir.findall(top)
assert len(instances)==len(re.findall(r'^  \w+ \S+ \(',top,re.M))
edges=collections.defaultdict(set)
boundary={}
for t,n,v in instances:
    pairs=pr.findall(v)
    assert len(pairs)==len(re.findall(r'\.\w+\(',v)),n
    p=dict(pairs); assert len(p)==len(pairs)
    if t in mods:
        pd={k:(d,z) for k,(d,z) in declarations(mods[t]).items() if d!='wire'}
        assert set(pd)==set(p),(t,set(pd)^set(p))
        for k,(_,z) in pd.items():assert len(expand(p[k]))==len(z),(t,k)
        dirs={k:d for k,(d,z) in pd.items()}
    else:
        assert t in prim,t
        dirs={k:d for d,keys in zip(('input','output','inout'),prim[t]) for k in keys.split()}
        assert set(dirs)==set(p),(t,n,set(dirs)^set(p))
    ins={b for k,x in p.items() if dirs[k] in ('input','inout') for b in expand(x)}
    outs={b for k,x in p.items() if dirs[k] in ('output','inout') for b in expand(x)}
    boundary[n]={'type':t,'inputs':sorted(ins),'outputs':sorted(outs)}
    for b in ins:edges[b].update(outs)
# Model global GSR dependency if remotely driven; constant input expected.
assert boundary['GSR']['inputs']==['VCC'] or any(x['type']=='GSR' and x['inputs']==['VCC'] for x in boundary.values())
# Global supply sources must not be outputs of anything besides constant cells.
for n,b in boundary.items():
    if set(b['outputs'])&{'VCC','GND'}:assert b['type'] in ('VCC','GND')
pads={b:d for d,bs in decl.values() if d!='wire' for b in bs}
outpads={b for b,d in pads.items() if d!='input'}
ps={b for b in outpads if b.startswith('PS_')}
qs={b for b,d in pads.items() if b.startswith('QSPI_')}
assert len(ps)==11 and len(qs)==6 and all(pads[b]=='input' for b in qs)
def reach(seeds,g=edges):
    seen=set(seeds); todo=list(seen)
    while todo:
        for n in g.get(todo.pop(),()):
            if n not in seen:seen.add(n); todo.append(n)
    return seen
def group(seeds):
    r=reach(seeds)
    return {'seeds':sorted(seeds),'reachable_signal_bits':len(r),'output_or_bidir_pad_bits':sorted(r&outpads),
            'other_output_pad_bits':sorted((r&outpads)-ps),'reachable_instances':sorted(n for n,b in boundary.items() if r&set(b['inputs'])),
            'internal_bits':sorted(r-outpads-set(seeds))}
mem=boundary['u_mem_system_top']
assert len(mem['outputs'])==20
results={'qspi_and_memory':group(qs|ps),'qspi_only':group(qs),
         'per_qspi_pin':{b:group({b}) for b in sorted(qs)},
         'psram_pad_inputs':group({b for b in ps if pads[b]=='inout'}),
         'memory_block_output_fault':group(set(mem['outputs'])),
         'uart_receive_external':group({'ESP32_MCU_D12','ESP32_MCU_D3'})}
for name in ('qspi_and_memory','qspi_only','psram_pad_inputs','memory_block_output_fault'):
    assert set(results[name]['output_or_bidir_pad_bits'])==ps,name
for b,v in results['per_qspi_pin'].items():assert set(v['output_or_bidir_pad_bits'])==ps,b
# Check actual protected output drivers.
drivers={b:[{'instance':n,'type':v['type'],'inputs':v['inputs']} for n,v in boundary.items() if b in v['outputs']] for b in ['CHG_EN_FPGA','CART_PWR_EN','CART_CTRL_OE','ESP32_IO0','ESP32_MCU_D4','POWER_DOWN_IO','LCD_PWM']+[f'LCD_DB[{i}]' for i in range(6)]}
for b,k in [('CHG_EN_FPGA','VCC'),('CART_PWR_EN','GND'),('CART_CTRL_OE','GND'),('ESP32_IO0','VCC'),('ESP32_MCU_D4','VCC'),('LCD_PWM','GND')]:
    assert len(drivers[b])==1 and drivers[b][0]['inputs']==[k] and drivers[b][0]['type']=='OBUF',(b,drivers[b])
for i in range(6):
    b=f'LCD_DB[{i}]'
    assert len(drivers[b])==1 and drivers[b][0]['type']=='OBUF' and drivers[b][0]['inputs']==['LCD_DB_d[5]']
# Negative controls: injected artificial top-level coupling must taint target.
probe=collections.defaultdict(set,{k:set(v) for k,v in edges.items()})
target_groups=['CHG_EN_FPGA','CART_PWR_EN','ESP32_EN','LCD_PWM','SCL','usb_pullup_en_o']
for target in target_groups:
    source=mem['outputs'][0]; probe[source].add(target)
    assert target in reach(qs,probe)
    probe[source].remove(target)
# Positive control: external UART graph must reach MCU transmit and other control.
r=results['uart_receive_external']['output_or_bidir_pad_bits']
assert 'ESP32_MCU_D11' in r
data={'netlist_sha256':hashlib.sha256(raw).hexdigest(),'modules':len(mods),'top_instances':len(instances),'top_signal_bits':len(all_bits),
      'top_pad_bits':len(pads),'output_or_bidir_pad_bits':len(outpads),'graph_edges':sum(len(v) for v in edges.values()),
      'memory_boundary':mem,'protected_pad_drivers':drivers,
      'video_boundary':boundary['u_vid_system_top'],'tests':results,'injected_fault_controls_passed':target_groups,
      'scope':'digital top-level connectivity only; all module inputs conservatively taint all outputs; no board/analog coupling, MCU feedback, timing/glitch/physical validation'}
print(json.dumps(data,indent=2))
