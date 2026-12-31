#!/usr/bin/env python3
"""Offline R09 visible LUT/FF audit. Opaque USB cores, GSR and electrical behavior excluded."""
import re,sys,itertools,json,hashlib
from pathlib import Path
s=Path(sys.argv[1]).read_text()
mods={x[1]:x[0] for x in re.finditer(r'^module (\S+)\s+\(.*?^endmodule[^\n]*',s,re.M|re.S)}
assert len(mods)==82
ir=re.compile(r'^  (\w+) (\S+) \(\n(.*?)^\);',re.M|re.S)
pr=re.compile(r'\.(\w+)\(\s*([^()]+?)\s*\)')
def instances(name):return {n:(t,dict(pr.findall(v))) for t,n,v in ir.findall(mods[name])}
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
top=instances('top')
pads={}
for port in ['CART_PWR_EN','CART_CTRL_OE']+[f'CART_A[{i}]' for i in range(16)]:
    drivers=[(n,t,p) for n,(t,p) in top.items() if port in [p.get('O'),p.get('IO')]]
    assert len(drivers)==1 and drivers[0][1:]==('OBUF',{'O':port,'I':'GND'}),(port,drivers)
    pads[port]='constant zero output'
assert re.search(r'^input CART_AUDIN;',mods['top'],re.M)
assert not any('CART_AUDIN' in p.values() for t,p in top.values())
# Every other cartridge output or bidirectional pin retains stock isolation idle cone.
for port in ['CART_CLK','CART_CS','CART_RD','CART_WR','CART_DATA_DIR_E']+[f'CART_D[{i}]' for i in range(8)]+['CART_RST']:
    drivers=[(n,t,p) for n,(t,p) in top.items() if port in [p.get('O'),p.get('IO')]]
    assert len(drivers)==1,(port,drivers)
    n,t,p=drivers[0]
    if port=='CART_RST':assert t=='IOBUF' and p['I']=='GND' and p['OEN']=='CART_CLK_d'
    elif port.startswith('CART_D['):assert t=='TBUF' and p['I']=='GND' and p['OEN']=='CART_CLK_d'
    else:assert t=='OBUF' and p['I']=='CART_CLK_d'
    pads[port]=t
ci=Circuit('cartridge_interface','hClk')
n=4**6;mask=(1<<n)-1;q=ci.initial(mask)
sync0=sync1=vv0=vv1=vv2=legacy=0
for k in range(6):
    strap=bitset((i>>(2*k))&1 for i in range(n))
    rst=bitset((i>>(2*k+1))&1 for i in range(n))
    inp={'hClk':mask,'low_battery_threshold_Z[6]':strap,'cartridge_reset_sync[1]':rst}
    q=ci.edge(q,inp,mask)
    sync0,sync1,vv0,vv1,vv2,legacy=strap&rst,sync0&rst,rst,vv0&rst,vv1&rst,((legacy&vv2)|(sync1&~vv2))&rst
    assert q['legacy']==legacy
    assert ci.calc(q,inp,mask)['CART_CLK_d']==legacy
# Actual synthesized identity parser: all opcode and argument pairs.
ep=Circuit('cartio_top','PHY_CLKOUT');pairs=65536;mask=(1<<pairs)-1
opbits=bits([i>>8 for i in range(pairs)],8);argbits=bits([i&255 for i in range(pairs)],8)
def inp(vals,valid=1,reset=0):
    return {'PHY_CLKOUT':mask,'cartio_stream_reset':scalar(reset,mask),'CARTIO_RX_DVAL':scalar(valid,mask)}|{f'CARTIO_RX_DATA[{b}]':v for b,v in enumerate(vals)}
def resp(q):return q['CARTIO_TX_DVAL'],[q[f'CARTIO_TX_DATA[{b}]'] for b in range(8)]
q=ep.edge(ep.initial(mask),inp(opbits),mask)
assert q['waiting_arg']==mask and resp(q)==(0,[0]*8)
assert sum((q[f'remaining[{b}]']==mask)<<b for b in range(26))==60000000
idle=ep.edge(q,inp(argbits,valid=0),mask)
assert idle['waiting_arg']==mask and resp(idle)==(0,[0]*8)
assert sum((idle[f'remaining[{b}]']==mask)<<b for b in range(26))==59999999
q2=ep.edge(q,inp(argbits),mask)
identity=bytes([14])+b'PIXSEL-R76-ID'
expected=[(i>>8==1 or (i>>8==16 and (i&255)<14),(~i)&255 if i>>8==1 else identity[i&255] if i>>8==16 and (i&255)<14 else 0) for i in range(pairs)]
assert resp(q2)==(bitset(x[0] for x in expected),bits([x[1] for x in expected],8))
assert q2['waiting_arg']==0
qreset=ep.edge(q,inp(argbits,valid=0,reset=1),mask)
assert qreset['waiting_arg']==0 and resp(qreset)==(0,[0]*8)
# All parser ports directly connected to the one USB instance. No other modules use these nets.
cp=top['u_cartio'][1];up=top['u_usb_top'][1]
for k,v in cp.items():
    assert up[k]==v
    if k!='PHY_CLKOUT':assert {(n,pin) for n,(t,p) in top.items() for pin,net in p.items() if net==v}=={('u_cartio',k),('u_usb_top',k)}
u=instances('usbuvcuart_top');params={n:int(v,16) for n,v in re.findall(r"^defparam (\S+)\.INIT=\d+'h([0-9a-fA-F]+);",mods['usbuvcuart_top'],re.M)}
g={}
for n,(t,p) in u.items():
    if t.startswith('LUT'):g[p['F']]=([p[f'I{i}'] for i in range(len(p)-1)],params[n])
    elif t=='INV':g[p['O']]=([p['I']],1)
def evalnet(n,e):
    if n in e:return e[n]
    if n=='GND':return 0
    if n=='VCC':return 1
    ins,tab=g[n];e[n]=(tab>>sum(evalnet(k,e)<<i for i,k in enumerate(ins)))&1
    return e[n]
def leaves(n):return {n} if n not in g else set.union(*(leaves(k) for k in g[n][0]))
assert leaves('cartio_block')=={'n19_5','usb_busreset','usb_online','usb_suspend','usb_highspeed'}
assert u['cartio_release_0_s2'][0]==u['cartio_release_1_s0'][0]=='DFFCE'
for n in ('cartio_release_0_s2','cartio_release_1_s0'):assert u[n][1]['CLEAR']=='cartio_block'
assert u['cartio_txfifo'][1]['cartio_stream_reset']==u['cartio_rxfifo'][1]['cartio_stream_reset']=='cartio_stream_reset'
assert u['cartio_txfifo'][1]['cartio_permit']=='cartio_permit'
# Independently vary all exposed status bits, release state, endpoint selection, commits.
keys=['n19_5','usb_busreset','usb_online','usb_suspend','usb_highspeed','cartio_release[0]','cartio_release[1]']+[f'endpt_sel[{i}]' for i in range(4)]+['usb_rxpktval','usb_txpktfin']
for v in itertools.product((0,1),repeat=len(keys)):
    e=dict(zip(keys,v));phy,bus,on,susp,hs,r0,r1,*_=v
    block=not phy or bus or not on or susp or not hs;permit=not block and r0 and r1
    sel=permit and sum(e[f'endpt_sel[{i}]']<<i for i in range(4))==6
    assert evalnet('cartio_block',e)==block
    assert evalnet('cartio_stream_reset',e)==(not permit)
    assert evalnet('cartio_permit',e)==permit
    assert evalnet('usb_txdat_7_4',e)==sel
    assert evalnet('cartio_rxcommit',e)==(sel and e['usb_rxpktval'])
    assert evalnet('cartio_txcommit',e)==(sel and e['usb_txpktfin'])
# Any asserted shared reset necessarily blocks parser RX-valid irrespective
# of independent FIFO count/empty inputs, including contradictory raw cuts.
for raw0,raw1,permit in itertools.product((0,1),repeat=3):
    e={'CARTIO_RX_DVAL_3':raw0,'CARTIO_RX_DVAL_4':raw1,'cartio_stream_reset':1-permit,'cartio_permit':permit}
    if not permit:assert evalnet('CARTIO_RX_DVAL',e)==0
print(json.dumps({'pads_checked':len(pads),'parser_rx_block_proven_under_shared_reset':True,'cart_audio_input_only':True,'strap_sequences':n if isinstance(n,int) else 4096,'strap_edges':24576,'parser_pairs':pairs,'expected_replies':sum(x[0] for x in expected),'shared_gate_cases':2**len(keys),'common_gate':True,'release_async_clear':True,'opaque_phy_reset_leaf':'n19_5','opaque_reset_equivalence_proven':False,'hardware_qualified':False},indent=2))
