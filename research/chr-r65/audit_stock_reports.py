#!/usr/bin/env python3
"""Compare owner report files against exact stock CST/SDC pins; no device access."""
import argparse,collections,hashlib,json,re
from pathlib import Path
from parse_html_tables import parse
a=argparse.ArgumentParser();a.add_argument('report_dir',type=Path);a.add_argument('constraint_dir',type=Path);p=a.parse_args()
def blob(path):
 b=path.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
cst=p.constraint_dir/'evt1_x2.cst';sdc=p.constraint_dir/'evt1_x2.sdc'
assert blob(cst)=='5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c'
assert blob(sdc)=='66a8415cb6226958e4d9f22a5294b1090c0f7972'
tp=p.report_dir/'evt1_x2_tr_content.html'; pp=p.report_dir/'evt1_x2.pin.html';rp=p.report_dir/'evt1_x2.rpt.txt';power=p.report_dir/'evt1_x2.power.html'
tables=parse(tp); sta=dict(tables[1][1]); assert sta['Numbers of Setup Violated Endpoints']=='0' and sta['Numbers of Hold Violated Endpoints']=='0'
tns=tables[4][1][1:];assert len(tns)==22 and all(float(x[2])==0 and int(x[3])==0 for x in tns)
path_names=['setup','hold','recovery','removal','minimum_pulse_width']
slacks={name:min(float(row[1]) for row in tables[i][1][1:]) for i,name in zip(range(5,10),path_names)}
assert all(v>0 for v in slacks.values())
raw=parse(pp)[1][1];cols=raw[0];rows={r[0]:dict(zip(cols,r)) for r in raw[1:]};assert len(rows)==125
loc={};props={}
for line in cst.read_text().splitlines():
 line=line.split('//')[0].strip()
 m=re.fullmatch(r'IO_LOC\s+"([^"]+)"\s+([^;]+);',line)
 if m:
  assert m[1] not in loc
  loc[m[1]]=m[2].strip()
 m=re.fullmatch(r'IO_PORT\s+(?:"([^"]+)"|(\S+))\s+(.+?);',line)
 if m: props.setdefault(m[1] or m[2],{}).update(dict(re.findall(r'(\w+)=([^\s;]+)',m[3])))
assert set(loc)==set(rows);assert len(set(loc.values()))==125
assert all(l==rows[n]['Loc./Bank'].split('/')[0] and rows[n]['Constraint']=='Y' for n,l in loc.items())
mapping={'IO_TYPE':'IO Type','DRIVE':'Drive','PULL_MODE':'Pull Mode','PULL_STRENGTH':'Pull Strength','BANK_VCCIO':'BankVccio'}
checked=0
for n,pprops in props.items():
 for k,v in pprops.items():
  assert n in rows and k in mapping and v==rows[n][mapping[k]],(n,k,v,rows[n].get(mapping[k]))
  checked+=1
assert checked==223
resource={}
r=rp.read_text()
for name in ['Logic','Register','CLS','I/O Port','BSRAM','DSP','ADC','PRIMARY','LW','GCLK_PIN','CLKDIV','DHCE','PLLA']:
 m=re.search(r'^\s*'+re.escape(name)+r'\s*\|\s*([0-9.]+)/([0-9.]+)\s*\|\s*(\d+)%',r,re.M)
 assert m,name
 resource[name]={'used':float(m[1]),'total':float(m[2]),'reported_utilization_pct':int(m[3])}
pt=parse(power)
assert dict(pt[2][1])['Total Power (mW)']=='182.665'
out={'checkpoint':'CHR-R64B-REPORT-REVIEW','compiler_version':'V1.9.12.04 (64-bit)','device':'GW5A-EV25UG256CC1/I0','revision':'A',
     'constraints':{'cst_git_blob':blob(cst),'sdc_git_blob':blob(sdc)},'reports_sha256':{x.name:sha(x) for x in sorted(p.report_dir.glob('evt1_x2*')) if x.is_file()},
     'timing':{'paths_analyzed':int(sta['Numbers of Paths Analyzed']),'endpoints_analyzed':int(sta['Numbers of Endpoints Analyzed']),'setup_violated_endpoints':0,'hold_violated_endpoints':0,'tns_summary_rows_zero':22,'worst_reported_slack_ns':slacks,'fmax_summary':[{'clock':x[1],'constraint':x[2],'actual':x[3]} for x in tables[3][1][1:]]},
     'pin_comparison':{'locations_match':125,'locations_total':125,'explicit_properties_match':checked,'explicit_properties_total':checked,'all_report_constraints_yes':True,'duplicate_pins':0},
     'resources':resource,'estimated_fpga_power_mw':182.665,'qualification':{'stock_compile':'PASS','reported_sta_setup_hold':'PASS','pin_constraint_comparison':'PASS','hardware_deployment':'BLOCKED','all_cdc_and_bus_assumptions_validated':False,'bitstreams_independently_read_back':False}}
print(json.dumps(out,indent=2))
