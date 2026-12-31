#!/usr/bin/env python3
"""Offline audit of owner R09 files. No programmer or connected-device operations."""
import sys,json,hashlib,re,collections
from pathlib import Path
d=Path(sys.argv[1]);stock=Path(sys.argv[2]);prior=Path(sys.argv[3]);cst=Path(sys.argv[4]);root=Path(__file__).resolve().parent.parent
for sub in ('r65_evidence','chr-r65','r73_evidence','chr-r73'):
    sys.path.insert(0,str(root/sub))
from parse_html_tables import parse
from inspect_fs import inspect
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((d/'CHR-R77-build-report.json').read_text())
assert sha(d/'CHR-R77-build-report.json')=='4b125efe048debc20d8958085316ffae6d6089abfd8153c7519422fb365f43b7'
for a in r['artifacts']:
    p=d/a['name'];assert p.stat().st_size==a['size_bytes'] and sha(p)==a['sha256']
sta=parse(d/'evt1_x2_tr_content.html');h=dict(sta[0][1]);run='R09-20261231-212551-fc99b895'
assert h['Tool Version']=='V1.9.12.04 (64-bit)' and h['Part Number']=='GW5A-EV25UG256CC1/I0' and h['Device Version']=='A' and run in h['Design File']
for n in ['gowin.stdout.log','evt1_x2.rpt.txt','evt1_x2.pin.html','evt1_x2.power.html','evt1_x2.vg','evt1_x2_syn.rpt.html']:
    assert run in (d/n).read_text(errors='replace'),n
s=dict(sta[1][1]);assert s['Numbers of Setup Violated Endpoints']==s['Numbers of Hold Violated Endpoints']=='0'
tns=sta[4][1][1:];assert len(tns)==22 and all(float(r[2])==int(r[3])==0 for r in tns)
slacks={k:min(float(r[1]) for r in sta[i][1][1:]) for i,k in zip(range(5,10),['setup','hold','recovery','removal','minimum_pulse_width'])}
assert all(v>0 for v in slacks.values())
assert (d/'evt1_x2.timing_paths').read_text().splitlines()[:3]==['=====','SETUP',str(slacks['setup'])]
def pins(p):
    t=parse(p)[1][1];return {r[0]:dict(zip(t[0],r)) for r in t[1:]}
pn=pins(d/'evt1_x2.pin.html');st=pins(stock);assert pn==st and len(pn)==125
c=cst.read_bytes();assert hashlib.sha1(b'blob '+str(len(c)).encode()+b'\0'+c).hexdigest()=='5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c'
loc={};props={}
for l in c.decode().splitlines():
    l=l.split('//')[0].strip()
    m=re.fullmatch(r'IO_LOC\s+"([^"]+)"\s+([^;]+);',l)
    if m:loc[m[1]]=m[2].strip()
    m=re.fullmatch(r'IO_PORT\s+(?:"([^"]+)"|(\S+))\s+(.+?);',l)
    if m:props.setdefault(m[1] or m[2],{}).update(dict(re.findall(r'(\w+)=([^\s;]+)',m[3])))
assert set(loc)==set(pn) and all(v==pn[k]['Loc./Bank'].split('/')[0] and pn[k]['Constraint']=='Y' for k,v in loc.items())
mapping={'IO_TYPE':'IO Type','DRIVE':'Drive','PULL_MODE':'Pull Mode','PULL_STRENGTH':'Pull Strength','BANK_VCCIO':'BankVccio'}
checked=0
for n,pr in props.items():
    for k,v in pr.items():assert pn[n][mapping[k]]==v;checked+=1
assert checked==223
log=(d/'gowin.stdout.log').read_text()
for token in ('GowinSynthesis finish','Placement and routing completed','Bitstream generation completed','Power analysis completed'):assert token in log
assert not (d/'gowin.stderr.log').read_bytes()
assert not any(re.search(r'\bERROR\b|\bFATAL\b|child process exited abnormally|unknown option|while executing',l,re.I) for l in log.splitlines())
w=lambda s:collections.Counter(re.sub(r'\("[^"]*":\d+\)$','',l) for l in s.splitlines() if re.search(r'\bWARN(?:ING)?\b',l,re.I))
a=w(log);b=w(prior.read_text());assert sum(a.values())==sum(b.values())==216
assert sum((a-b).values())==sum((b-a).values())==1
fs=(d/'evt1_x2.fs').read_bytes();si,bits=inspect(fs);assert bits==(d/'evt1_x2.bin').read_bytes()
assert si['security_header_present'] and si['crc_header_enabled'] and not si['compressed_header']
header={k.decode():v.decode() for k,v in [line[2:].split(b': ',1) for line in fs.splitlines()[:24] if line.startswith(b'//') and b': ' in line]}
assert header['UserCode']=='0x50585276' and header['CRCCheck']=='ON' and header['SecurityBit']=='ON'
assert header['BackgroundProgramming']=='OFF'
power=dict(parse(d/'evt1_x2.power.html')[2][1])
usage=dict(dict(parse(d/'evt1_x2_syn.rpt.html')[:6])['Resource Usage Summary'][1:])
print(json.dumps({'checkpoint':'CHR-R78','run':run,'file_hashes':{p.name:sha(p) for p in sorted(d.iterdir()) if p.is_file()},'timing':{'paths':int(s['Numbers of Paths Analyzed']),'endpoints':int(s['Numbers of Endpoints Analyzed']),'tns_zero_rows':len(tns),'minimum_slack_ns':slacks},'pin_locations':len(loc),'explicit_attributes':checked,'all_report_fields_match_stock':True,'stock_field_differences':0,'warnings':{'total':216,'new':dict(a-b),'removed':dict(b-a),'unresolved_clock_relationships':[l for l in a if 'CK3000' in l]},'synthesis_usage':usage,'estimated_power_mw':power,'configuration':si,'fs_bin_exact_equivalence':True,'usercode_in_header':header['UserCode'],'background_programming_header':header['BackgroundProgramming'],'hardware_qualified':False,'device_calls':0},indent=2))
