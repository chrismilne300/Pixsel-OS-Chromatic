#!/usr/bin/env python3
"""Conservative visible register-to-register structural CDC inventory.
No device or bitstream access. Opaque IP, memory and special cells are cuts.
Counts potential connectivity, NOT timed paths, functional sensitization or CDC certification.
"""
import argparse, collections, hashlib, json, re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('netlist',type=Path);p.add_argument('r72_receipt',type=Path);a=p.parse_args()
data=a.netlist.read_bytes()
assert hashlib.sha256(data).hexdigest()=='4dc682785f9699a87d24b69af73f03492c8cfd99d5585276b0b597cdb36dcb4b'
prior=json.loads(a.r72_receipt.read_text())
assert len(prior['timing']['unresolved_clock_relationships'])==4
text=data.decode().replace('\r\n','\n')
modules={m[1]:m[0] for m in re.finditer(r'^module (\S+)\s+\(.*?^endmodule[^\n]*',text,re.M|re.S)}
assert len(modules)==82
decl=re.compile(r'^(input|output|inout|wire)\s+(?:\[(\d+):(\d+)\]\s+)?(\S+)\s*;',re.M)
inst_re=re.compile(r'^  (\S+)\s+(\S+)\s+\(\n(.*?)^\);',re.M|re.S)
pin_re=re.compile(r'\.(\\[^\s]+|\w+)\s*\(\s*([^()]+?)\s*\)')
def bus(n,h,l):
    if h is None:return [n]
    hi,lo=int(h),int(l); return [f'{n}[{i}]' for i in range(hi,lo+(-1 if hi>lo else 1),-1 if hi>lo else 1)]
parsed={}
for name,body in modules.items():
    vectors={}; ports={}; cells=[]
    for d,hi,lo,n in decl.findall(body):
        bits=bus(n,hi or None,lo or None)
        assert n not in vectors,(name,n)
        vectors[n]=bits
        if d!='wire':ports[n]=bits
    for t,n,b in inst_re.findall(body):
        entries=pin_re.findall(b); pins=dict(entries)
        assert not re.sub(r'[\s,]','',pin_re.sub('',b)), (name,n,b[:200])
        assert len(entries)==len(pins),(name,n)
        cells.append((t,n,pins))
    assert not re.search(r'^\s*assign\s',body,re.M),name
    parsed[name]=(vectors,ports,cells)
# Resolve actual port bit bindings (module ports can be partial vectors in Gowin netlist).
def expand(expr,vec):
    expr=expr.strip()
    if expr.startswith('{') and expr.endswith('}'):
        # Gowin concatenations here are flat, not replications.
        return sum((expand(x,vec) for x in expr[1:-1].split(',')),[])
    if expr in vec:return vec[expr]
    k=re.fullmatch(r'(.+?)\s*\[(\d+)(?::(\d+))?\]',expr)
    if k:
        return bus(k[1],k[2],k[3] or k[2])
    # Only declared simple expressions accepted.
    raise AssertionError(('unsupported expression',expr))
idmap={}; names=[]
def nid(n):
    if n not in idmap:idmap[n]=len(names); names.append(n)
    return idmap[n]
edges=collections.defaultdict(list); reverse=collections.defaultdict(list); regs=[]; cut=collections.Counter(); cut_paths=collections.defaultdict(list); counts=collections.Counter()
def add_edge(src,dst,cell):
    edges[src].append((dst,cell));reverse[dst].append((src,cell))
def flat(mod,path,parent=None):
    vec,ports,cells=parsed[mod]
    local={}
    for b in vec.values():
        for k in b:local[k]=parent[k] if parent and k in parent else nid(path+'/'+k)
    def xpin(expr):
        return [local[k] for k in expand(expr,vec)]
    for t,n,pins in cells:
        full=path+'/'+n
        pp={k:xpin(v) for k,v in pins.items()}
        counts[t]+=1
        if t in parsed:
            _,cp,_=parsed[t]; binding={}
            for k,v in pp.items():
                assert k in cp and len(cp[k])==len(v),(path,t,n,k,len(cp.get(k,[])),len(v))
                binding.update(zip(cp[k],v))
            if set(binding)!=set(sum(cp.values(),[])): cut['UNCONNECTED_HIERARCHY_PORT_BITS']+=len(set(sum(cp.values(),[]))-set(binding));cut_paths['UNCONNECTED_HIERARCHY_PORT_BITS'].append(full)
            flat(t,full,binding)
        elif t.startswith('DFF'):
            assert t in ('DFFRE','DFFCE','DFFSE','DFFPE'),t
            assert len(pp['CLK'])==len(pp['Q'])==1
            reg={'path':full,'clock':pp['CLK'][0],'q':pp['Q'][0],'inputs':{k:v for k,v in pp.items() if k not in ('CLK','Q')},'type':t}
            regs.append(reg)
        elif t.startswith('LUT') or t.startswith('MUX2_LUT') or t in ('INV','ALU','ROM16','IBUF','OBUF'):
            outs={'F'} if t.startswith('LUT') else {'O'} if t.startswith('MUX2_LUT') or t in ('INV','IBUF','OBUF') else {'SUM','COUT'} if t=='ALU' else {'DO'}
            assert outs&pp.keys(),(t,pp.keys())
            for k in outs&pp.keys():
                for dst in pp[k]:
                    for pin in pp.keys()-outs:
                        for src in pp[pin]:add_edge(src,dst,full)
        elif t in ('GND','VCC','GSR','PLLA'):
            pass
        else:
            cut[t]+=1
            cut_paths[t].append(full)
flat('top','top')
assert len(regs)>4500
qdomain={r['q']:r['clock'] for r in regs}
clock_names={
    'QSPI_CLK':'top/QSPI_CLK_d',
    'xClk':'top/xClk',
    'hClk':'top/hClk',
    'gClk':'top/AUD_MCLK_d',
    'USB_60MHz':'top/PHY_CLKOUT',
    'fClk':'top/fClk',
    'pClk':'top/pClk'
}
# Determine actual internal PHY clock through exact divider pin binding.
clock_ids_by_name=collections.Counter(names[r['clock']] for r in regs)
for clock,count in clock_ids_by_name.items():
    if '/u_USB_SoftPHY_Top/' in clock and 'sclk' in clock:
        clock_names['PHY_internal_sclk']=clock
clockids={k:idmap[v] for k,v in clock_names.items()}
clock_register_counts={k:sum(r['clock']==v for r in regs) for k,v in clockids.items()}
assert all(clock_register_counts[k]>0 for k in ('QSPI_CLK','xClk','gClk','USB_60MHz'))
# Find nearest source-domain registers per distinct asynchronous receiving pin.
# BFS from actual Q outputs; stop at register boundaries and opaque nodes.
def roots_for(domain):
    queue=collections.deque()
    prev={}
    origin={}
    for r in regs:
        if r['clock']==clockids[domain]:
            src=r['q']; prev[src]=None;origin[src]=r['path'];queue.append(src)
    while queue:
        i=queue.popleft()
        for j,via in edges.get(i,[]):
            if j not in prev:
                prev[j]=(i,via);origin[j]=origin[i];queue.append(j)
    return prev,origin
def groups(path):
    parts=path.split('/')
    return '/'.join(parts[1:3]) if len(parts)>3 else parts[1] if len(parts)>2 else 'top'
results=[]
pairs=[('QSPI_CLK','xClk'),('xClk','QSPI_CLK'),('hClk','USB_60MHz'),('USB_60MHz','hClk'),('gClk','USB_60MHz'),('USB_60MHz','gClk')]
if 'PHY_internal_sclk' in clockids:pairs += [('gClk','PHY_internal_sclk'),('PHY_internal_sclk','gClk')]
# Check other visible console clocks too, including derived core clock.
clockids['core_derived']=idmap['top/u_emu_system_top/n4_6']
pairs += [(src,dst) for clk in ('fClk','xClk','pClk','QSPI_CLK','core_derived') for src,dst in [(clk,'USB_60MHz'),('USB_60MHz',clk)]]
for launch,latch in pairs:
    prev,origin=roots_for(launch)
    hits=[]
    for r in regs:
        if r['clock']!=clockids[latch]:continue
        for pin,ns in r['inputs'].items():
            for portnet in ns:
                if portnet not in prev:continue
                current=portnet; path=[]
                while prev[current] is not None:
                    fr,via=prev[current]; path.append(via); current=fr
                hits.append({'launch_register':origin[portnet], 'capture_register':r['path'],'capture_pin':pin,'combinational_cells':list(reversed(path)),'target_net':names[portnet]})
    hitgroups=collections.Counter(groups(x['capture_register']) for x in hits)
    results.append({'launch':launch,'latch':latch,'potential_receiving_pins':len(hits),'receiver_registers':len({x['capture_register'] for x in hits}),'sink_groups':dict(hitgroups),'witnesses':hits})
# Also check entire identity endpoint and two FIFO modules for DFF clock purity.
scope={}
for prefix in ['top/u_cartio/','top/u_usb_top/cartio_rxfifo/','top/u_usb_top/cartio_txfifo/']:
    rs=[r for r in regs if r['path'].startswith(prefix)]
    scope[prefix]={'visible_flipflops':len(rs),'clocks':dict(collections.Counter(names[r['clock']] for r in rs))}
    assert rs and all(r['clock']==clockids['USB_60MHz'] for r in rs)
out={'checkpoint':'CHR-R72','netlist_sha256':hashlib.sha256(data).hexdigest(),'r72_directed_clock_warnings':prior['timing']['unresolved_clock_relationships'],'elaborated_modules':len(modules),'visible_flipflops':len(regs),'signals':len(names),'clock_register_counts':clock_register_counts,'all_visible_register_clock_names':dict(clock_ids_by_name),'unknown_or_sequential_boundary_cuts':dict(cut),'cut_path_examples':{k:v[:4] for k,v in cut_paths.items()},'identity_and_fifo_clock_purity':scope,'crossing_inventory':results,'limitations':'Path witnesses only. Conservative combinational dependence, one nearest source per receiving pin, no timing/functional sensitization; hard IP, RAM and unknown cells cut; not full CDC qualification.'}
print(json.dumps(out,indent=2))
