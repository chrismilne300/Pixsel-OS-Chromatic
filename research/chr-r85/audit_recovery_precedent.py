#!/usr/bin/env python3
"""Compare exact reported older loader and inspect community recovery wrapper.
Run only selected AST definitions with fake process/serial/file/time APIs.
Never import community module, open a real device, run a programmer, read or write a cart.
"""
import ast, contextlib, hashlib, io, json, re, sys
from pathlib import Path
from types import SimpleNamespace
old,new,community,top=map(Path,sys.argv[1:5])
expected={
 (old,'gowin.cpp'):'13834946bfb5a6dc77153765a32af2f5b3164458',
 (old,'gwu2x_jtag.cpp'):'764abad0f48c898583a580c98c4128db6ab73a76',
 (old,'fsparser.cpp'):'3d9a22ce15c0580b444dfb0404fb03692d80abe6',
 (new,'gowin.cpp'):'4c25190837300d599ba94ae27d250d6b6377bd45',
 (new,'gwu2x_jtag.cpp'):'764abad0f48c898583a580c98c4128db6ab73a76',
 (new,'fsparser.cpp'):'19820763b897696da6094b5d12bb0a1904de5d1b',
 (community,'cli.py'):'807070dde20de227aa9e41201beb580ab67337b4',
 (community,'README.md'):'e76f6908107936d4160117e6a725e128156bd142',
}
def sha(b):return hashlib.sha1(b'blob %d\x00'%len(b)+b).hexdigest()
for (base,n),h in expected.items():assert sha((base/n).read_bytes())==h,(base,n)
def body(s,sig):
    i=s.index(sig); start=s.index('{',i); depth=0
    for j in range(start,len(s)):
        if s[j]=='{':depth+=1
        if s[j]=='}':
            depth-=1
            if depth==0:return s[i:j+1]
    raise AssertionError(sig)
a=(old/'gowin.cpp').read_text(); b=(new/'gowin.cpp').read_text()
methods=['detectFamily','send_command','readReg32','reset','programSRAM','program','enableCfg','disableCfg','readStatusReg','readUserCode','pollFlag','writeSRAM','eraseSRAM','sendClkUs']
comparison={}
for n in methods:
    sig='Gowin::'+n+'('
    x,y=body(a,sig),body(b,sig)
    comparison[n]={'identical':x==y,'sha256_v111':hashlib.sha256(x.encode()).hexdigest(),'sha256_v120':hashlib.sha256(y.encode()).hexdigest()}
assert all(v['identical'] for v in comparison.values())
assert (old/'gwu2x_jtag.cpp').read_bytes()==(new/'gwu2x_jtag.cpp').read_bytes()
# The two parser versions differ in input validation. Compare the checksum
# summation loop only, not the whole parse path, and verify the explicit GW5 skip.
for s in [a,b]:assert re.search(r'case 0x0001281b:.*?skip_checksum = true;',s,re.S)
p,q=[(r/'fsparser.cpp').read_text() for r in [old,new]]
def sumloop(s):
    return re.search(r'for \(uint32_t pos = 0; pos < tmp.size\(\); pos\+=16\)\s+_checksum \+= .*?;',s).group(0)
assert sumloop(p)==sumloop(q)
# Confirm source-level off state explicitly covers USB-powered switch-off;
# no assertion about exact physical PCB rails or power discharge.
stock=top.read_bytes()
assert sha(stock)=='fa60189ec47c85caad67815f07bdb326cfab59cf'
st=stock.decode()
assert 'powered off USB but' in st and 'power switch off.' in st
assert 'ERST(usbrst | POWER_ON_FPGA)' in st and 'assign POWER_DOWN_IO = 1\'bZ;' in st
# Execute exact selected functions only; no import of third-party module.
source=(community/'cli.py').read_text(); parsed=ast.parse(source)
selected=['fpga','cart_session','transact','cmd_loopback']
nodes=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name in selected]
assert {n.name for n in nodes}==set(selected)
code=compile(ast.Module(body=nodes,type_ignores=[]),'verified-community-functions-fake-only','exec')
class FakeSerial:
    def __init__(self,mode,record):self.mode=mode;self.record=record;self.data=b''
    def __enter__(self):return self
    def __exit__(self,*args):self.record.append('serial-close')
    def reset_input_buffer(self):self.record.append('serial-clear')
    def write(self,data):self.data=data
    def flush(self):pass
    def read(self,n):
        if self.mode=='short':return self.data[:1]
        if self.mode=='wrong-id':return bytes([0x99])+self.data[1:]
        if self.mode=='bad-echo':return self.data[:-1]+b'\x99'
        return self.data
def scenario(name,**cfg):
    calls=[]; observed=[]; time_steps=[]; body_entered=False; error=None
    def run(argv,**kw):
        # Stub only; command kind recorded but never launched.
        assert 'timeout' not in kw
        kind='reset' if argv[-1]=='--reset' else 'load'
        calls.append(kind)
        outcome=cfg.get(kind,'ok')
        if outcome=='exception':raise OSError('injected process exception')
        if outcome=='nonzero':return SimpleNamespace(returncode=1,stdout='',stderr='injected')
        return SimpleNamespace(returncode=0,stdout='injected result',stderr='')
    def ports(pattern):
        return cfg.get('ports',['FAKE_PORT']) if 'usbmodem' in pattern else []
    def serial_open(port,*args,**kwargs):
        observed.append(port)
        if cfg.get('serial_open')=='exception':raise OSError('injected serial open failure')
        return FakeSerial(cfg.get('reply'),observed)
    def fail(msg):raise SystemExit(msg)
    env={'contextmanager':contextlib.contextmanager,'subprocess':SimpleNamespace(run=run),
         'sys':SimpleNamespace(exit=fail),'Path':lambda f:SimpleNamespace(is_file=lambda:cfg.get('present',True)),
         'CART_CLINIC_FS':'FAKE_FILE','PORT':cfg.get('port'),'PORT_GLOBS':('usbmodem','ttyACM'),
         'glob':SimpleNamespace(glob=ports),'time':SimpleNamespace(sleep=lambda t:time_steps.append(t)),
         'serial':SimpleNamespace(Serial=serial_open),'CMD_LOOPBACK':1}
    exec(code,env)
    stream=io.StringIO()
    try:
        with contextlib.redirect_stdout(stream):
            if cfg.get('action')=='body-error':
                with env['cart_session']():
                    body_entered=True;raise RuntimeError('injected body error')
            else:env['cmd_loopback'](None)
    except (SystemExit,OSError,RuntimeError) as e:error=type(e).__name__
    return {'name':name,'fake_process_calls':calls,'fake_serial_events':observed,'simulated_sleep_calls':len(time_steps),
            'exception':error,'printed':stream.getvalue().strip(),'body_entered':body_entered}
cases=[
 ('normal',{},['load','reset'],None,'PASS'),
 ('missing-file',{'present':False},[], 'SystemExit',''),
 ('load-nonzero',{'load':'nonzero'},['load'],'SystemExit',''),
 ('load-exception',{'load':'exception'},['load'],'OSError',''),
 ('no-port',{'ports':[]},['load','reset'],'SystemExit',''),
 ('serial-open-exception',{'serial_open':'exception'},['load','reset'],'OSError',''),
 ('body-exception',{'action':'body-error'},['load','reset'],'RuntimeError',''),
 ('short-reply',{'reply':'short'},['load','reset'],'SystemExit',''),
 ('wrong-command-reply',{'reply':'wrong-id'},['load','reset'],'SystemExit',''),
 ('wrong-payload',{'reply':'bad-echo'},['load','reset'],None,'FAIL'),
 ('unrelated-first-port-echo',{'ports':['ZZ_CORRECT','AA_UNRELATED']},['load','reset'],None,'PASS'),
 ('reset-nonzero-after-echo',{'reset':'nonzero'},['load','reset'],'SystemExit','PASS'),
 ('reset-exception-after-echo',{'reset':'exception'},['load','reset'],'OSError','PASS'),
 ('body-error-plus-reset-error',{'action':'body-error','reset':'nonzero'},['load','reset'],'SystemExit',''),
]
results=[]
for name,cfg,calls,err,printed in cases:
    r=scenario(name,**cfg)
    assert (r['fake_process_calls'],r['exception'],r['printed'])==(calls,err,printed),r
    results.append(r)
assert next(r for r in results if r['name']=='unrelated-first-port-echo')['fake_serial_events'][0]=='AA_UNRELATED'
print(json.dumps({'community_commit':'a637538ca326df6c8f9483b46426368e5ad62c02',
 'loader_v111_commit':'85be4fa02b2dd6a83716d7dfac3d25bbd260ff7b',
 'loader_v120_commit':'befbab4f646207dbaf1daf8b144dd980ad283dd5',
 'verified_blobs':{str(base)+'/'+n:h for (base,n),h in expected.items()},
 'identical_gowin_methods':comparison,'gwu2x_bridge_byte_identical':True,'checksum_summation_loop_identical':True,
 'stock_top_sha256':hashlib.sha256(stock).hexdigest(),'stock_usb_switch_off_is_logic_state':True,
 'fake_scenarios':results,'scenario_count':len(results),
 'scope':'exact pinned source comparison and 14 fake recovery-wrapper cases; not hardware test, no external program started or USB accessed'},indent=2))
