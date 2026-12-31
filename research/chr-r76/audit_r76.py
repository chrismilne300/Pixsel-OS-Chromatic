#!/usr/bin/env python3
"""Reproduce the six-file source delta and check stock pad and isolation invariants."""
import hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
r07=Path(sys.argv[1]); upstream=Path(sys.argv[2]); cfg=Path(sys.argv[3])
c=root/'diagnostics/patch'
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def sec(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable,str(root/'generate_r76.py'),str(r07/'patch'),str(c/'cartridge_interface.v'),str(cfg),d],check=True)
    assert {f.name:f.read_bytes() for f in Path(d).iterdir()}=={f.name:f.read_bytes() for f in c.iterdir()}
    subprocess.run([sys.executable,str(root/'make_compile_package.py'),str(r07),str(upstream),str(cfg),str(c),d],check=True)
    for f in ('Build-Gowin-R09.ps1','Diagnostic-Delta-R09.json','Build-Manifest-R04.json','Start-Build-R09.cmd','LICENSE'):
        assert (Path(d)/f).read_bytes()==(root/'diagnostics'/f).read_bytes(),f
ref=json.loads((root/'fixtures/stock-port-reference.json').read_text())
t=(c/'top.v').read_text(); old=(r07/'patch/top.v').read_text()
u=(c/'usbuvcuart_top.v').read_text()
ports={}
for direction,width,name in re.findall(r'^\s*(input|output|inout)\s+(?:reg\s+|wire\s+)?(\[\d+:\d+\])?\s*(\w+)\s*(?:,|=|$)',sec(t,'module top','    );') if '    );' in t else t[:t.index(');')],re.M):
    ports[name]={'dir':direction,'width':width}
assert ports==ref['ports'],(set(ports)^set(ref['ports']),[(k,ports[k],ref['ports'][k]) for k in ports.keys()&ref['ports'].keys() if ports[k]!=ref['ports'][k]])
assert len(ports)==91
assert sum(abs(int(w.split(':')[0][1:])-int(w.split(':')[1][:-1]))+1 if w else 1 for w in (v['width'] for v in ports.values()))==125
assert blob((c/'cartridge_interface.v').read_bytes())=='3c57ff59b16706f2a5bf4474582ebc7b3d554170'
for x in ["assign CART_PWR_EN = 1'b0;","assign CART_CTRL_OE = 1'b0;","assign core_cart_d_in = 8'b0;","assign cartridge_ready = 1'b0;"]:assert x in t,x
for a,b in [('    mem_system_top #(ISSIMU)','    wire IR_RX_FILTER;'),('    system_monitor u_system_monitor(','    // Identity endpoint'),('    UART2\n','    assign I2S_BCLK')]:assert sec(t,a,b)==sec(old,a,b)
for x in ['RESET_IN || PHY_RESET || usb_busreset','always @(posedge pClk or posedge cartio_block)','assign cartio_permit = !cartio_stream_reset;','assign cartio_stream_reset = cartio_block || !(&cartio_release);']:assert x in u,x
assert u.count('syn_keep=1')==6
assert u.count('.reset       (cartio_stream_reset)')==2
identity=''.join(re.findall(r'identity_byte = "(.)";',(c/'cartio_top.v').read_text()))
assert identity=='PIXSEL-R76-ID'
assert "16'h0276" in u and '"PIXSEL R76 ID (DEBUG)"' in u
assert (c/'system_monitor.sv').read_text().replace("MINOR = 6'd8;","MINOR = 6'd7;")==(r07/'patch/system_monitor.sv').read_text()
assert (c/'evt1_x2_process_config.json').read_text().replace('"USERCODE": "50585276"','"USERCODE": "1337D00D"')==cfg.read_text()
assert '"SECURITY_BIT": true' in cfg.read_text() and '"CRC_CHECK": true' in cfg.read_text()
print(json.dumps(dict(checkpoint='CHR-R76',exact_regeneration=True,stock_port_groups=91,stock_port_bits=125,identity=identity,security_crc_retained=True,expected_usercode='50585276',source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(c.iterdir())},hardware_operations=0),indent=2))
