#!/usr/bin/env python3
"""Independent LUT/FF cone checks on exact R07 synthesis. Opaque USB IP is a cut."""
import argparse,hashlib,itertools,json,re,collections
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('netlist',type=Path);a=p.parse_args()
data=a.netlist.read_bytes();assert hashlib.sha256(data).hexdigest()=='4dc682785f9699a87d24b69af73f03492c8cfd99d5585276b0b597cdb36dcb4b'
s=data.decode().replace('\r\n','\n');mods={x[1]:x[0] for x in re.finditer(r'^module (\S+)\s+\(.*?^endmodule[^\n]*',s,re.M|re.S)}
ir=re.compile(r'^  (\S+) (\S+) \(\n(.*?)^\);',re.M|re.S);pr=re.compile(r'\.(\\[^\s]+|\w+)\(\s*([^()]+?)\s*\)')
class Cone:
    def __init__(self,name):
        self.name=name;self.gates={};self.ff={};self.cells={}
        b=mods[name];params={n:int(v,16 if f=='h' else 2) for n,f,v in re.findall(r"^defparam (\S+)\.INIT=\d+'([hb])([0-9a-fA-F]+);",b,re.M)}
        for t,n,v in ir.findall(b):
            pins=dict(pr.findall(v));self.cells[n]=(t,pins)
            if t.startswith('LUT'):
                assert n in params
                self.gates[pins['F']]=([pins[f'I{i}'] for i in range(len(pins)-1)],params[n])
            elif t=='INV':self.gates[pins['O']]=([pins['I']],1)
            elif t in ('DFFCE','DFFRE','DFFSE','DFFPE'):self.ff[pins['Q']]=(n,t,pins,params.get(n))
    def leaves(self,n):
        if n not in self.gates:return {n}
        return set.union(*(self.leaves(x) for x in self.gates[n][0]))
    def calc(self,n,e,mask):
        if n in e:return e[n]
        if n=='GND':return 0
        if n=='VCC':return mask
        ins,tab=self.gates[n];v=[self.calc(x,e,mask) for x in ins]
        def lut(v,t):
            if not v:return mask if t&1 else 0
            lo=lut(v[:-1],t);hi=lut(v[:-1],t>>(1<<(len(v)-1)));return (lo&~v[-1])|(hi&v[-1])
        e[n]=lut(v,tab);return e[n]
    def initial(self,names):return {n:self.ff[n][3] for n in names}
    def edge(self,state,inputs):
        e=state|inputs;out={}
        for n in state:
            _,t,p,_=self.ff[n];assert t in ('DFFCE','DFFRE')
            clear=self.calc(p['CLEAR' if t=='DFFCE' else 'RESET'],e,1)
            out[n]=0 if clear else self.calc(p['D'],e,1) if self.calc(p['CE'],e,1) else state[n]
        return out
    def exhaustive(self,nets,extras=()):
        leaves=sorted((set.union(*(self.leaves(n) for n in nets))|set(extras))-{'VCC','GND'})
        assert len(leaves)<=22,leaves
        cases=1<<len(leaves);mask=(1<<cases)-1
        def vec(i):
            if i<3:
                b=sum(((k>>i)&1)<<k for k in range(8))
                return int.from_bytes(bytes([b])*(cases//8),'little') if cases>=8 else b&mask
            k=1<<(i-3);return int.from_bytes((bytes(k)+b'\xff'*k)*(cases//(16*k)),'little')
        env={n:vec(i) for i,n in enumerate(leaves)}
        return env,mask,cases
u=Cone('usbuvcuart_top')
# The controller+PHY output reset signals are NOT visible through encrypted cores.
# Exercise them independently; coherent subset compared with source contract,
# and deliberately contradictory inputs counted rather than classified as actual faults.
outs=['cartio_block','CARTIO_STREAM_RESET','usb_txdat_7_4','cartio_txcommit','cartio_rxcommit','n1529_6']
extra=['CARTIO_RX_DVAL_3']
e,mask,cases=u.exhaustive(outs,extra)
rst=(~e['n19_5'])&mask;rst_not=e['n316_8'];bus=e['usb_busreset'];online=e['usb_online'];suspend=e['usb_suspend'];hs=e['usb_highspeed'];rel=e['cartio_release[0]']&e['cartio_release[1]']
ep6=~e['endpt_sel[0]']&e['endpt_sel[1]']&e['endpt_sel[2]']&~e['endpt_sel[3]']&mask
block=(rst|~online|suspend|~hs)&mask
permit=(~block&rel)&mask
select=(ep6&rst_not&~bus&online&~suspend&hs&rel)&mask
assert u.calc('cartio_block',e,mask)==block
assert u.calc('CARTIO_STREAM_RESET',e,mask)==(~permit&mask)
assert u.calc('usb_txdat_7_4',e,mask)==select
assert u.calc('cartio_txcommit',e,mask)==(select&e['usb_txpktfin'])
assert u.calc('cartio_rxcommit',e,mask)==(select&e['usb_rxpktval'])
assert u.calc('n1529_6',e,mask)==(permit&e['CARTIO_TX_DVAL'])
assert u.calc('CARTIO_RX_DVAL',e,mask)==(permit&e['CARTIO_RX_DVAL_3'])
coherent=~(rst^((~rst_not|bus)&mask))&mask
assert ((select^(ep6&permit))&coherent)==0
# Actual gate cones implement the source interface for coherent opaque signals.
inconsistent=(~coherent)&mask
parser_permit_during_controller_block=(permit&(~rst_not|bus)&inconsistent&e['CARTIO_RX_DVAL_3']).bit_count()
controller_permit_during_parser_reset=(select&~permit&inconsistent).bit_count()
# Actual timeout-counter reset gate: clear unless permitted and idle (no raw RX valid); parser pop independently checked above.
e2,ma2,n3=Cone('cartio_top').exhaustive(['n445_5'])
ep=Cone('cartio_top')
assert ep.calc('n445_5',e2,ma2)==(~(e2['cartio_release[0]']&e2['cartio_release[1]']&~e2['cartio_block']&~e2['CARTIO_RX_DVAL_3'])&ma2)
# Test every data/length/control output against the EP-only gate, independent
# of class reply data and opaque reset flags. Each output gets its own exhaustive leaf space.
mux_cases=0;out_counts={}
for n in [f'usb_txdat[{i}]' for i in range(8)]+[f'usb_txdat_len[{i}]' for i in range(12)]+['usb_txcork','usb_txval','usb_rxrdy']:
    ex=['endpt_sel[0]','endpt_sel[1]','endpt_sel[2]','endpt_sel[3]','n316_8','usb_busreset','usb_online','usb_suspend','usb_highspeed','cartio_release[0]','cartio_release[1]']
    e,m,nc=u.exhaustive([n],ex);mux_cases+=nc;out_counts[n]=nc
    ep0=~(e['endpt_sel[0]']|e['endpt_sel[1]']|e['endpt_sel[2]']|e['endpt_sel[3]'])&m
    ep6=~e['endpt_sel[0]']&e['endpt_sel[1]']&e['endpt_sel[2]']&~e['endpt_sel[3]']&m
    permitted=e['n316_8']&~e['usb_busreset']&e['usb_online']&~e['usb_suspend']&e['usb_highspeed']&e['cartio_release[0]']&e['cartio_release[1]']&m
    select=ep6&permitted;disabled=~(ep0|select)&m;actual=u.calc(n,e,m)
    if n=='usb_txcork':
        assert actual&disabled==disabled and actual&ep0==0 and actual&select==(e['cartio_txcork']&select)
    elif n=='usb_txval':
        assert actual==(ep0&e['n316_8']&(e['cuart_txval']|e['cuvc_txval']|e['cuac_txval']))
    elif n=='usb_rxrdy':
        def anyfree(prefix):return e[f'{prefix}[9]']|e[f'{prefix}[10]']|e[f'{prefix}[11]']|e[f'{prefix}[12]']
        assert actual==((ep0&e['n316_8'])|(select&anyfree('cartio_rxfifo_free')&anyfree('cartio_txfifo_free')))
    else:
        assert actual&disabled==0
        v=n.replace('usb_txdat','cartio_txdat')
        assert actual&select==(e.get(v,0)&select)
# Simulate actual visible FFs for boot reset and release. Input lock=0 forces async-clear
# outputs in the two-state model; it says nothing about electrical recovery/removal.
t=Cone('top');boot=[n for n in t.ff if n.startswith(('esp_boot_release[','ESP_BOOT_DELAY_COUNTER[','ESP_BOOT_DELAY_SHIFT[')) or n=='ESP32_EN_d'];assert len(boot)==23
assert all(t.ff[n][1]=='DFFCE' and t.ff[n][2]['CLK']=='AUD_MCLK_d' and t.ff[n][2]['CLEAR']=='n678_6' and t.ff[n][3]==0 for n in boot)
def boot_run():
    q=t.initial(boot)
    for i in range(1,32772):
        q=t.edge(q,{'AUD_RESET_d':1})
        assert q['ESP32_EN_d']==int(i==32771)
    assert not any(t.edge(q,{'AUD_RESET_d':0}).values())
    return i
boot_edges=boot_run()
rs=[n for n in u.ff if n.startswith(('reset_release[','rst_cnt['))];assert len(rs)==10
q=u.initial(rs);assert all(u.ff[n][3]==0 and u.ff[n][2]['CLK']=='PHY_CLKOUT' for n in rs)
for i in range(1,35):
    q=u.edge(q,{'usbrst':0,'POWER_ON_FPGA_d':0,'pll_locked':1})
    assert u.calc('RESET_IN',q|{'usbrst':0,'POWER_ON_FPGA_d':0,'pll_locked':1},1)==int(i<34)
for pin in ['usbrst','POWER_ON_FPGA_d','pll_locked']:
    inp={'usbrst':0,'POWER_ON_FPGA_d':0,'pll_locked':1};inp[pin]^=1
    assert u.calc('RESET_IN',q|inp,1)==1
    assert not any(u.edge(q,inp).values())
# Check release bits directly over all states, block combinations and in-progress flags.
names=['cartio_release[0]','cartio_release[1]'];release_cases=0
for vals in itertools.product((0,1),repeat=8):
    r0,r1,rx,tx,reset,online,suspend,hs=vals
    q=dict(zip(names,[r0,r1]));inp={'usb_rxact':rx,'usb_txact':tx,'n19_5':1-reset,'usb_online':online,'usb_suspend':suspend,'usb_highspeed':hs}
    blocked=reset or not online or suspend or not hs
    expected=(0,0) if blocked else (1,1) if r0 and r1 else (int(not(rx or tx)),r0)
    out=u.edge(q,inp);assert tuple(out[n] for n in names)==expected;release_cases+=1
print(json.dumps({'checkpoint':'CHR-R72','netlist_sha256':hashlib.sha256(data).hexdigest(),'opaque_status_and_gate_cases':cases,'coherent_status_cases':coherent.bit_count(),'opaque_inconsistent_status_cases':inconsistent.bit_count(),'hypothetical_parser_permit_while_controller_blocks_raw_pop_cases':parser_permit_during_controller_block,'hypothetical_ep6_select_while_parser_reset_cases':controller_permit_during_parser_reset,'independent_mux_output_case_sum':mux_cases,'mux_output_cases':out_counts,'release_next_state_cases':release_cases,'boot_ff_count':len(boot),'boot_enable_rising_edge':boot_edges,'usb_release_edge':i,'limitations':'Unobservable n316_8 and n19_5 originate in encrypted controller/PHY. Inconsistency tests hypothetical only. No physical recovery/metastability or bitstream equivalence proof; actual gate endpoint isolation confirmed only for visible netlist.'},indent=2))
