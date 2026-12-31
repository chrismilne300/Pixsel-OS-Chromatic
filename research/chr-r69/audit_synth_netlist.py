#!/usr/bin/env python3
"""Scope-limited, fail-closed structural and two-state functional netlist audit.
No bitstream operations. Models only visible LUTs, INV, constants and DFF(R/C)E.
Does not model timing, analog behaviour, GSR/configuration, encrypted USB, or P&R.
"""
import argparse, collections, hashlib, itertools, json, re
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('netlist',type=Path)
p.add_argument('synthesis_report',type=Path)
p.add_argument('stdout_log',type=Path)
a=p.parse_args()
raw=a.netlist.read_bytes()
s=raw.decode('utf-8').replace('\r\n','\n')
log=a.stdout_log.read_text(errors='replace')
run='R06A-20261231-183355-2312b4ef'
assert 'Tool Version: V1.9.12.04 (64-bit)(89079)' in s[:300]
assert 'Part Number: GW5A-EV25UG256CC1/I0' in s[:300]
assert run in s[:20000] and run in log
assert 'Thu Dec 31 18:36:40 2026' in s[:300]
report=a.synthesis_report.read_text(errors='replace')
assert run in report and 'V1.9.12.04 (64-bit)' in report and 'Thu Dec 31 18:36:42 2026' in report
assert 'GowinSynthesis finish' in log and 'Placement and routing completed' in log
mods={m[1]:m[0] for m in re.finditer(r'^module (\w+)\s*\(.*?^endmodule[^\n]*',s,re.M|re.S)}
assert len(mods)==len(re.findall(r'^module \w+\s*\(',s,re.M))
inst_re=re.compile(r'^  (\w+) (\S+) \(\n(.*?)^\);',re.M|re.S)
pin_re=re.compile(r'\.(\w+)\(\s*([^()]+?)\s*\)')
def instances(m):
    items={}
    for t,n,body in inst_re.findall(mods[m]):
        pins=dict(pin_re.findall(body))
        assert len(pins)==len(pin_re.findall(body)) and n not in items
        items[n]=(t,pins)
    return items
def ports(m):
    return {n:d for d,n in re.findall(r'^(input|output|inout)\s+(?:\[\d+:\d+\]\s+)?(\w+)\s*;',mods[m],re.M)}
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.stdout_log)=='b83c0aa6e3bd1517454621d5a404c45d0c9c96695549230cffd83f59a4d0a08a', 'R68 routed report linkage'
def find_pin(inst,port):
    return [(n,t,p) for n,(t,p) in inst.items() if port in [p.get('O'),p.get('IO')]]
top=instances('top')
# Cross-check synthesis report's design/tool and resource summary using
# the already verified sibling parser. Do not serialize private source paths.
import sys
for sibling in ('r65_evidence','chr-r65'):
    parser_path=Path(__file__).resolve().parents[1]/sibling
    if (parser_path/'parse_html_tables.py').is_file():
        sys.path.insert(0,str(parser_path));break
from parse_html_tables import parse
tables=dict(parse(a.synthesis_report)[:6])
usage=dict(tables['Resource Usage Summary'][1:])
assert {k:int(usage[k]) for k in ('I/O Port','I/O Buf','IBUF','OBUF','TBUF','IOBUF','Register','BSRAM')}=={'I/O Port':125,'I/O Buf':115,'IBUF':26,'OBUF':45,'TBUF':27,'IOBUF':15,'Register':7692,'BSRAM':46}
for kind in ('IBUF','OBUF','TBUF','IOBUF'):
    assert sum(t==kind for t,v in top.values())==int(usage[kind])
util={r[0]:r[1:] for r in tables['Resource Utilization Summary'][1:]}
assert util['Logic']==['14331(12746 LUT, 1476 ALU, 109 ROM16) / 23040','63%']
assert util['Register']==['7692 / 23595','33%'] and util['BSRAM']==['46 / 56','83%']

assert top['GND_cZ']==('GND',{'G':'GND'})
assert top['VCC_cZ']==('VCC',{'V':'VCC'})
# Verify every CART_* physical output or bidirectional bit individually.
pads={}
for port in ['CART_PWR_EN','CART_CTRL_OE','CART_CLK','CART_CS','CART_RD','CART_WR','CART_DATA_DIR_E']+[f'CART_A[{i}]' for i in range(16)]+[f'CART_D[{i}]' for i in range(8)]+['CART_RST','CART_AUDIN']:
    drivers=find_pin(top,port)
    assert len(drivers)==1,(port,drivers)
    n,t,pins=drivers[0]
    if port in ('CART_PWR_EN','CART_CTRL_OE'):
        assert t=='OBUF' and pins=={'O':port,'I':'GND'}
    elif port in ('CART_CLK','CART_CS','CART_RD','CART_WR','CART_DATA_DIR_E'):
        assert t=='OBUF' and pins=={'O':port,'I':'CART_CLK_d'}
    elif port=='CART_RST':
        assert (t,pins)==('IOBUF',{'O':'CART_RST_in','IO':port,'I':'GND','OEN':'CART_CLK_d'})
    else:
        assert (t,pins)==('TBUF',{'O':port,'I':'GND','OEN':'CART_CLK_d'})
    pads[port]={'primitive':t,'instance':n,'input':pins['I'],'oen':pins.get('OEN')}
# All top-level cart pins accounted for; CART_DET input remains in native detection.
assert {n for n in ports('top') if n.startswith('CART_')}=={n.split('[')[0] for n in pads}|{'CART_DET'}
assert top['u_cartridge_interface']==('cartridge_interface',{'hClk':'hClk','low_battery_threshold_Z':'low_battery_threshold_Z[6]','cartridge_reset_sync':'cartridge_reset_sync[1]','CART_CLK_d':'CART_CLK_d'})
assert top['VERSION_DET_ibuf']==('IBUF',{'O':'low_battery_threshold_Z[6]','I':'VERSION_DET'})
assert top['CART_DET_ibuf']==('IBUF',{'O':'CART_DET_d','I':'CART_DET'})
# Check ALL top-level uses of CART_CLK_d and CART_RST_in, not merely expected drivers.
users=[(n,port) for n,(t,pins) in top.items() for port,net in pins.items() if net=='CART_CLK_d']
assert len(users)==32
assert set(users)=={(v['instance'],'OEN' if v['oen'] else 'I') for v in pads.values() if v['oen'] or v['input']=='CART_CLK_d'}|{('u_cartridge_interface','CART_CLK_d')}
assert [(n,port) for n,(t,pins) in top.items() for port,net in pins.items() if net=='CART_RST_in']==[('CART_RST_iobuf','O')]
for name in ('emu_system_top','cartio_top','usbuvcuart_top'):
    assert not any(n.startswith('CART_') or n in ('cartridge_ready','POWER_GOOD','core_cart_d_in') for n in ports(name))
cp=top['u_cartio'][1]; up=top['u_usb_top'][1]
assert set(cp)==set(ports('cartio_top'))=={'PHY_CLKOUT','capture_reset','CARTIO_RX_DVAL_3','n19_7','CARTIO_RX_DATA','CARTIO_TX_FLUSH','CARTIO_TX_DVAL','CARTIO_TX_DATA'}
for key,net in cp.items():
    assert up[key]==net
    if key.startswith('CARTIO_'): assert {(n,k) for n,(t,pins) in top.items() for k,v in pins.items() if v==net}=={('u_usb_top',key),('u_cartio',key)}
# Decode the actual pad control LUT; output is legacy OR state[2].
ci=instances('cartridge_interface')
assert ci['CART_A_0_s2']==('LUT2',{'F':'CART_CLK_d','I0':'legacy','I1':'state[2]'})
assert "defparam CART_A_0_s2.INIT=4'hE;" in mods['cartridge_interface']
assert ci['state_2_s1']==('DFFCE',{'Q':'state[2]','D':'n336_7','CLK':'hClk','CLEAR':'n19_6','CE':'state[2]'})
assert "defparam state_2_s1.INIT=1'b0;" in mods['cartridge_interface']
# state[2] = 0 is inductive: CE=Q, init=0, async clear=0. Therefore output=legacy.
# Bit-parallel interpreter for actual visible gates (not RTL).
class Circuit:
    def __init__(self,name,clock):
        self.mod=name; self.clock=clock; self.ff={}; self.ops=[]
        m=mods[name]; ii=instances(name)
        assert len(ii)==len(re.findall(r'^  \w+ \S+ \(',m,re.M))
        assert not re.search(r'^\s*assign\b',m,re.M)
        param={k:(int(v,16) if fmt=='h' else int(v,2)) for k,fmt,v in re.findall(r"^defparam (\S+)\.INIT=\d+'([hb])([0-9a-fA-F]+);",m,re.M)}
        known={'GND','VCC'}; self.inputnames=[]
        for d,hi,lo,k in re.findall(r'^(input|output)\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;',m,re.M):
            if d=='input':
                for v in [k] if not hi else [f'{k}[{i}]' for i in range(int(lo),int(hi)+1)]:
                    known.add(v); self.inputnames.append(v)
        pending=[]
        for n,(t,v) in ii.items():
            if t in ('DFFRE','DFFCE'):
                r='RESET' if t=='DFFRE' else 'CLEAR'
                assert set(v)=={'Q','D','CLK',r,'CE'} and v['CLK']==clock and n in param
                assert v['Q'] not in known
                known.add(v['Q']); self.ff[v['Q']]=(t,v['D'],v[r],v['CE'],param[n])
            elif t.startswith('LUT'):
                # Some netlist LUT3 cells have an I3 pin and 16-bit INIT: require
                # all actual pin names contiguous; interpret by actual input count.
                ins=[v[f'I{i}'] for i in range(len(v)-1)]
                assert set(v)=={'F'}|{f'I{i}' for i in range(len(ins))} and n in param
                pending.append((v['F'],ins,param[n]))
            elif t=='INV':
                assert set(v)=={'O','I'}
                pending.append((v['O'],[v['I']],1))
            else:
                assert (t,v) in [('VCC',{'V':'VCC'}),('GND',{'G':'GND'})],(name,n,t,v)
        while pending:
            rem=[]
            for out,ins,tab in pending:
                if set(ins)<=known:
                    assert out not in known
                    known.add(out); self.ops.append((out,ins,tab))
                else: rem.append((out,ins,tab))
            assert len(rem)<len(pending),(name,rem[:3])
            pending=rem
        assert all({d,r,e}<=known for _,d,r,e,_ in self.ff.values())
    def initial(self,mask): return {q:mask if v[-1] else 0 for q,v in self.ff.items()}
    @staticmethod
    def lut(xs,tab,mask):
        if not xs:return mask if tab&1 else 0
        n=1<<(len(xs)-1)
        lo=Circuit.lut(xs[:-1],tab,mask)
        hi=Circuit.lut(xs[:-1],tab>>n,mask)
        return (lo & ~xs[-1]) | (hi & xs[-1])
    def calc(self,q,inp,mask):
        env={'GND':0,'VCC':mask}|q|inp
        assert set(self.inputnames)<=env.keys()
        for out,ins,tab in self.ops:env[out]=self.lut([env[x] for x in ins],tab,mask)
        return env
    def edge(self,q,inp,mask):
        env=self.calc(q,inp,mask)
        return {k:((env[d]&env[e])|(q[k]&~env[e]))&~env[r]&mask for k,(_,d,r,e,_) in self.ff.items()}
def bitset(vals): return int.from_bytes(bytes_packed(vals),'little')
def bytes_packed(vals):
    vals=list(vals)
    out=bytearray((len(vals)+7)//8)
    for i,v in enumerate(vals): out[i//8]|=bool(v)<<(i%8)
    return out
def bits(vals,width):return [bitset((v>>b)&1 for v in vals) for b in range(width)]
def scalar(v,mask):return mask if v else 0
ci_model=Circuit('cartridge_interface','hClk')
# 4^6 separate sequences of strap and reset inputs; check actual sampled
# legacy and the reachable state[2] invariant against RTL semantics.
n=4**6; mask=(1<<n)-1
q=ci_model.initial(mask); sync0=sync1=vv0=vv1=vv2=legacy=0
for k in range(6):
    strap=bitset((i>>(2*k))&1 for i in range(n))
    rst=bitset((i>>(2*k+1))&1 for i in range(n))
    q=ci_model.edge(q,{'hClk':mask,'low_battery_threshold_Z[6]':strap,'cartridge_reset_sync[1]':rst},mask)
    sync0,sync1,vv0,vv1,vv2,legacy=strap&rst,sync0&rst,rst,vv0&rst,vv1&rst,((legacy&vv2)|(sync1&~vv2))&rst
    assert q['legacy']==legacy and q['state[2]']==0
    env=ci_model.calc(q,{'hClk':mask,'low_battery_threshold_Z[6]':strap,'cartridge_reset_sync[1]':rst},mask)
    assert env['CART_CLK_d']==legacy
# Stable legacy strap: explicit initial/post-edge timing, including delayed latch.
qq=ci_model.initial(1); legacy_trace=[qq['legacy']]
for _ in range(6):
    qq=ci_model.edge(qq,{'hClk':1,'low_battery_threshold_Z[6]':1,'cartridge_reset_sync[1]':1},1)
    legacy_trace.append(qq['legacy'])
assert legacy_trace==[0,0,0,1,1,1,1]
# Independently check the visible USB FIFO pop combinational cone. Exhaust all
# 25 effective bits (13 committed RX count, 11 TX free bits [12:2], permit).
# This excludes actual FIFO state generation and opaque permit generation.
usb=instances('usbuvcuart_top')
params={k:int(v,16) for k,v in re.findall(r"^defparam (\S+)\.INIT=\d+'h([0-9a-fA-F]+);",mods['usbuvcuart_top'],re.M)}
drivers={}
for name,(t,pin) in usb.items():
    if t.startswith('LUT'):
        assert pin['F'] not in drivers
        drivers[pin['F']]=(name,pin)
leafs=[f'cartio_rxfifo_count[{i}]' for i in range(13)]+[f'cartio_txfifo_free[{i}]' for i in range(2,13)]+['n19_7']
cases=1<<len(leafs); umask=(1<<cases)-1
def vector_var(b):
    if b<3:
        byte=sum(((i>>b)&1)<<i for i in range(8))
        pattern=bytes([byte])*(cases//8)
    else:
        run=1<<(b-3)
        pattern=(bytes(run)+bytes([255])*run)*(cases//(16*run))
    return int.from_bytes(pattern,'little')
uenv={k:vector_var(i) for i,k in enumerate(leafs)}
def cone(net):
    if net not in uenv:
        name,pin=drivers[net]
        uenv[net]=Circuit.lut([cone(pin[f'I{i}']) for i in range(len(pin)-1)],params[name],umask)
    return uenv[net]
from functools import reduce
from operator import or_
expect_rx=reduce(or_,[uenv[k] for k in leafs[:13]])
expect_free=reduce(or_,[uenv[k] for k in leafs[13:24]])
assert cone('CARTIO_RX_DVAL')==(expect_rx&expect_free&uenv['n19_7'])
assert cone('CARTIO_RX_DVAL_3')==(expect_rx&expect_free)
del uenv,umask,expect_rx,expect_free
# Endpoint's two-byte command/argument truth table, with actual LUT/FFs.
ep=Circuit('cartio_top','PHY_CLKOUT')
pairs=65536; mask=(1<<pairs)-1
opbits=bits([i>>8 for i in range(pairs)],8); argbits=bits([i&255 for i in range(pairs)],8)
def inp(vals,valid=1,reset=0,permit=1,mask=mask):
    return {'PHY_CLKOUT':mask,'capture_reset':scalar(reset,mask),'n19_7':scalar(permit,mask),'CARTIO_RX_DVAL_3':scalar(valid,mask)}|{f'CARTIO_RX_DATA[{b}]':v for b,v in enumerate(vals)}
def response(q,mask):return (q['CARTIO_TX_DVAL'],q['CARTIO_TX_FLUSH'],[q[f'CARTIO_TX_DATA[{b}]'] for b in range(8)])
q=ep.initial(mask)
q=ep.edge(q,inp(opbits),mask)
assert q['waiting_arg']==mask and response(q,mask)==(0,0,[0]*8)
# Source declares 60,000,000-cycle timeout and explicitly indexed identity.
assert sum((q[f'remaining[{b}]']==mask)<<b for b in range(26))==60000000
idle=ep.edge(q,inp(argbits,valid=0),mask)
assert idle['waiting_arg']==mask and response(idle,mask)==(0,0,[0]*8)
assert sum((idle[f'remaining[{b}]']==mask)<<b for b in range(26))==59999999
q2=ep.edge(q,inp(argbits),mask)
ident=bytes([14])+b'PIXSEL-R67-ID'
expected=[(i>>8==1 or (i>>8==16 and (i&255)<14),i>>8==3,(~i)&255 if i>>8==1 else ident[i&255] if i>>8==16 and (i&255)<14 else 0) for i in range(pairs)]
assert response(q2,mask)==(bitset(x[0] for x in expected),bitset(x[1] for x in expected),bits([x[2] for x in expected],8))
assert q2['waiting_arg']==0
# Explicit reset in coherent transport state, idle backpressure, timeout edge cases.
qreset=ep.edge(q,inp(argbits,valid=1,reset=1,permit=0),mask)
assert qreset['waiting_arg']==0 and response(qreset,mask)==(0,0,[0]*8)
# Adversarial inconsistent input combination: reset asserted while opaque PHY
# permit stays asserted. This is NOT an observed real USB state.
qcontradict=ep.edge(q,inp(argbits,valid=1,reset=1,permit=1),mask)
contradict_response_pairs=qcontradict['CARTIO_TX_DVAL'].bit_count()
contradict_flush_pairs=qcontradict['CARTIO_TX_FLUSH'].bit_count()
assert qcontradict['waiting_arg']==0
qhold=ep.edge(q,inp(argbits,valid=1,permit=0),mask)
assert qhold['waiting_arg']==mask and response(qhold,mask)==(0,0,[0]*8)
for remaining in (0,1,2,3,59999999,60000000):
    qq=q.copy()
    for b in range(26):qq[f'remaining[{b}]']=scalar((remaining>>b)&1,mask)
    qq=ep.edge(qq,inp(argbits,valid=0),mask)
    assert qq['waiting_arg']==scalar(remaining>1,mask)
    if remaining>1:
        assert sum((qq[f'remaining[{b}]']==mask)<<b for b in range(26))==remaining-1
    assert response(qq,mask)==(0,0,[0]*8)
out={'checkpoint':'CHR-R69','hashes':{'netlist':sha(a.netlist),'synthesis_report':sha(a.synthesis_report),'stdout':sha(a.stdout_log)},'provenance':'Matching R06A run, timestamps, tool and target in owner uploads; not signed or bitstream-equivalence evidence','modules':len(mods),'synthesis_resources':{'logic':14331,'registers':7692,'bsram':46,'io_ports':125,'top_level_primitive_counts':{k:int(usage[k]) for k in ('IBUF','OBUF','TBUF','IOBUF')}},'cartridge_pad_audit':pads,'power_enable':'constant GND','control_oe':'constant GND','pad_mode_logic':'CART_CLK_d = legacy OR state[2]; state[2] initialized 0, CE=state[2], async clear; therefore zero inductive in binary model','new_board_post_configuration':'CART_CLK/CS/RD/WR/DIR low; all 26 bidir FPGA pads driven low; external electrical path not qualified','legacy_board_after_strap_latch':'CART_CLK/CS/RD/WR/DIR high; all 26 bidir pads released (OEN=1; Gowin UG304-1.3.8E sections 3.6.3 and 3.6.4)','legacy_stable_strap_latch_trace':legacy_trace,'primitive_reference':'https://cdn.gowinsemi.com.cn/UG304E.pdf (sections 3.6.3 and 3.6.4, 1.3.8E)','legacy_startup_note':'legacy initializes to 0, so bidirectional outputs may be driven low until synchronized strap sampled; electrical review remains open','native_core':'No synthesized cartridge data/control port on emu_system_top; CART_RST input dead; CART_DET retained for native detection','endpoint':'All CARTIO data/valid/flush nets link only endpoint and USB module; clock/PHY permit shared by retained board logic; no cartridge pin interface','logic_tests':{'cart_interface_primitive_count':len(ci),'strap_reset_sequences':n,'strap_reset_edges':n*6,'endpoint_primitive_count':len(instances('cartio_top')),'opcode_arg_pairs':pairs,'expected_reply_pairs':sum(x[0] for x in expected),'expected_flush_pairs':sum(x[1] for x in expected),'timeout_boundary_values':6,'visible_usb_pop_truth_table_cases':cases,'reset_and_coherent_permit_test':'PASS','inconsistent_reset_permit_response_pairs':contradict_response_pairs,'inconsistent_reset_permit_flush_pairs':contradict_flush_pairs},'qualification':{'visible_post_synthesis_structure':'PASS','modeled_visible_endpoint_function':'PASS','board_electrical_and_startup':'OPEN','encrypted_USB_PHY_permit_and_reset':'OPEN','CDC':'OPEN','independent_recovery':'OPEN','routed_bitstream_equivalence':'NOT_ESTABLISHED','hardware_deployment':'BLOCKED','device_calls':0,'sd_card_access':'NOT_DEMONSTRATED'}}
print(json.dumps(out,indent=2))
