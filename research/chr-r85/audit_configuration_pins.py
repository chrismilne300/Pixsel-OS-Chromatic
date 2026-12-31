#!/usr/bin/env python3
"""Actual compiled full package report cross-check, offline.
The report is not independent silicon observation or a PCB schematic.
"""
import hashlib,json,re,sys
from pathlib import Path
stock,candidate,stockcfg,candcfg,netlist,stockreceipt,candreceipt,options=map(Path,sys.argv[1:9])
srec=json.loads(stockreceipt.read_text())['reports_sha256']
crec=json.loads(candreceipt.read_text())['file_hashes']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(stock)==srec['evt1_x2.rpt.txt']
assert digest(candidate)==crec['evt1_x2.rpt.txt']
assert digest(netlist)==crec['evt1_x2.vg']
assert digest(stockcfg)=='5fa33fabe888d640fc64a073d006661e8476791148914148fab9cbf28c127406'
assert digest(candcfg)=='1bf2bbaaa76442cb295b507526d8733d8207d9f5956b6ba0714439d26064b79e'
def rows(path):
    s=path.read_text().split('8. All Package Pins')
    assert len(s)==2
    d={}
    for l in s[1].splitlines():
        if '|' not in l:continue
        v=[x.strip() for x in l.split('|')]
        if not re.fullmatch(r'[A-Z]+\d+/\d+',v[0]):continue
        assert len(v)==18 and v[0] not in d
        d[v[0]]=v[1:]
    return d
a,b=rows(stock),rows(candidate)
assert len(a)==len(b)==191 and set(a)==set(b)
fields=['signal','direction','site','configuration_alias','io_type','drive','pull_mode','pci_clamp','hysteresis','open_drain','vref','single_resistor','diff_resistor','bank_vccio','pull_strength','ctle','adc_input']
differences=[]
for k in a:
    if a[k]!=b[k]:
        d=[{'field':f,'stock':x,'candidate':y} for f,x,y in zip(fields,a[k],b[k]) if x!=y]
        assert d==[{'field':'direction','stock':'io','candidate':'out'}]
        differences.append({'site':k,'signal':a[k][0],'changes':d})
assert {x['signal'] for x in differences}=={f'CART_D[{i}]' for i in range(8)}
# Independently confirm each "out" is a tri-state output cell, not a permanently
# driven pad; the receive logic was optimized away in this identity candidate.
top=re.search(r'^module top \(.*?^endmodule',netlist.read_text(),re.M|re.S).group(0)
inst=re.compile(r'^  (\w+) (\S+) \(\n(.*?)^\);',re.M|re.S)
ports=re.compile(r'\.(\w+)\(\s*([^()]+?)\s*\)')
instances=[(t,n,dict(ports.findall(v))) for t,n,v in inst.findall(top)]
for d in differences:
    sig=d['signal']
    matches=[(t,n,p) for t,n,p in instances if sig in (p.get('O'),p.get('IO'))]
    assert len(matches)==1,(sig,matches)
    t,n,p=matches[0]
    assert t=='TBUF' and p=={'O':sig,'I':'GND','OEN':'CART_CLK_d'},(sig,p)
    d['actual_netlist']={'primitive':t,'constant_input':'GND','output_enable_net':'CART_CLK_d'}
# Dedicated / alternative configuration pin labels reported by actual tool.
alias_rx=r'(^|/)(?:EMCCLK|CCLK|MCS_N|MOSI|MISO|MI[0-9]|SSPI_\w+|MODE[0-2]|DONE|READY|RECONFIG_N|TCK|TDI|TMS|TDO)(/|$)'
critical={k:dict(zip(fields,r)) for k,r in b.items() if re.search(alias_rx,r[3])}
assert len(critical)==20 and all(a[k]==b[k] for k in critical)
dedicated={v['configuration_alias']:v for v in critical.values() if v['configuration_alias'] in {'TCK','TDI','TMS','TDO','MODE0','MODE1','MODE2','DONE','READY','RECONFIG_N'}}
assert len(dedicated)==10 and all(r['signal']=='-' for r in dedicated.values())
assert [dedicated[k]['direction'] for k in ('TCK','TDI','TMS','TDO')]==['in','in','in','out']
# Match all configuration settings; the USERCODE delta is the only difference.
x,y=map(lambda p:json.loads(p.read_text()),[stockcfg,candcfg])
assert set(x)==set(y) and len(x)==99
delta={k:[x[k],y[k]] for k in x if x[k]!=y[k]}
assert delta=={'USERCODE':['1337D00D','50585276']}
o=options.read_text()
for key,setting in {'JTAG':'use_jtag_as_gpio','SSPI':'use_sspi_as_gpio','MSPI':'use_mspi_as_gpio','MODE_IO':'use_mode_as_gpio','READY':'use_ready_as_gpio','DONE':'use_done_as_gpio','BACKGROUND_PROGRAMMING':'bg_programming'}.items():
    assert re.search(r'^\s*'+key+r'\s+'+setting+r'\s*$',o,re.M)
assert all(not y[k] for k in ('JTAG','MODE_IO','DONE','READY','RECONFIG_N','PROGRAM_DONE_BYPASS','turn_off_bg'))
assert y['BACKGROUND_PROGRAMMING']=='jtag_sspi_qsspi'
assert y['CRC_CHECK'] and y['SECURITY_BIT'] and y['MULTIBOOT_MODE']=='Single'
print(json.dumps({'stock_report_sha256':digest(stock),'candidate_report_sha256':digest(candidate),'candidate_netlist_sha256':digest(netlist),
 'rows_in_all_package_pins_table':len(a),'identical_rows':len(a)-len(differences),'differences':differences,
 'configuration_related_rows':critical,'dedicated_configuration_aliases_unassigned_to_user_logic':sorted(dedicated),
 'process_config_fields':len(x),'config_delta':delta,'retained_options':{k:y[k] for k in ('JTAG','MODE_IO','DONE','READY','RECONFIG_N','BACKGROUND_PROGRAMMING','CRC_CHECK','SECURITY_BIT','SSPI','MSPI','CPU','I2C','MULTIBOOT_MODE','MSPI_JUMP','PROGRAM_DONE_BYPASS','turn_off_bg')},
 'scope':'Actual compiler reports and visible netlist; 191 listed I/O rows, not all 256 package balls; no physical strap voltages, startup timing, board wiring or actual recovery observed'},indent=2))
