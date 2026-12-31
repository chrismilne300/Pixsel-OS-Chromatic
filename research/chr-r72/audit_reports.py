#!/usr/bin/env python3
"""R07 owner report receipts only; no device or bitstream operations."""
import argparse,hashlib,json,re,collections,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('upload',type=Path);p.add_argument('cst',type=Path);p.add_argument('r71_diagnostics',type=Path);a=p.parse_args()
for d in ('r65_evidence','chr-r65'):
    candidate=Path(__file__).resolve().parents[1]/d
    if (candidate/'parse_html_tables.py').is_file():sys.path.insert(0,str(candidate));break
from parse_html_tables import parse
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=['CHR-R72-build-report(1).json','gowin.stdout(5).log','evt1_x2.rpt(3).txt','evt1_x2.pin(3).html','evt1_x2_tr_content(3).html','evt1_x2.power(3).html','evt1_x2(2).timing_paths','evt1_x2(1).vg','evt1_x2_syn.rpt(1).html']
f={n:a.upload/n for n in files}
r=json.loads(f[files[0]].read_text()); d=json.loads((a.r71_diagnostics/'Diagnostic-Delta-R07.json').read_text())
assert r['tool']=='CHR-R72' and r['candidate_identity']=='PIXSEL-R71-ID' and r['stage']=='complete' and r['status']=='IDENTITY_OUTPUT_PRESENT_REVIEW_REQUIRED'
assert r['compile_exit_code']==0 and r['output_error_lines']==0 and r['pinned_inputs_verified']==92 and r['source_verified'] and r['compilation_attempted'] and not r['firmware_loaded'] and r['device_calls']==0
assert r['diagnostic_manifest_sha256']==sha(a.r71_diagnostics/'Diagnostic-Delta-R07.json') and r['diagnostic_source_delta']==d['source_deltas']
for e in d['source_deltas']:assert sha(a.r71_diagnostics/e['payload'])==e['patched_sha256']
assert r['stock_recovery_asset']['sha256']=='3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde' and r['stock_recovery_asset']['size_bytes']==7465794 and r['stock_recovery_asset']['installed_flash_equivalence']==False
assert r['isolated_sdc_delta']['patched_sha256']=='6ed9579d50452635cd4f19c023294e639fd08ce9cb0ccad55a5007403b35b384'
run='R07-20261231-194018-92aed9c9'
sta=parse(f[files[4]]); h=dict(sta[0][1]);assert run in h['Design File'] and h['Part Number']=='GW5A-EV25UG256CC1/I0' and h['Tool Version']=='V1.9.12.04 (64-bit)' and h['Device Version']=='A'
for k in [files[1],files[2],files[3],files[5],files[7],files[8]]:assert run in f[k].read_text(errors='replace'), k
s=dict(sta[1][1]);assert s['Numbers of Setup Violated Endpoints']==s['Numbers of Hold Violated Endpoints']=='0'
tns=sta[4][1][1:];assert len(tns)==22 and all(float(r[2])==int(r[3])==0 for r in tns)
slacks={k:min(float(r[1]) for r in sta[i][1][1:]) for i,k in zip(range(5,10),['setup','hold','recovery','removal','minimum_pulse_width'])}
assert all(v>0 for v in slacks.values())
paths=f[files[6]].read_text().splitlines(); assert paths[:3]==['=====','SETUP',str(slacks['setup'])]
# Pin locations and explicit pinned attributes; match every field to R06A.
c=a.cst.read_bytes();assert hashlib.sha1(b'blob '+str(len(c)).encode()+b'\0'+c).hexdigest()=='5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c'
loc={};props={}
for l in c.decode().splitlines():
    l=l.split('//')[0].strip()
    m=re.fullmatch(r'IO_LOC\s+"([^"]+)"\s+([^;]+);',l)
    if m:loc[m[1]]=m[2].strip()
    m=re.fullmatch(r'IO_PORT\s+(?:"([^"]+)"|(\S+))\s+(.+?);',l)
    if m:props.setdefault(m[1] or m[2],{}).update(dict(re.findall(r'(\w+)=([^\s;]+)',m[3])))
def pins(path):
    t=parse(path)[1][1]; return {r[0]:dict(zip(t[0],r)) for r in t[1:]}
pn=pins(f[files[3]]); prior=pins(a.upload/'evt1_x2.pin(2).html')
assert pn==prior and set(loc)==set(pn) and len(pn)==125 and all(l==pn[n]['Loc./Bank'].split('/')[0] and pn[n]['Constraint']=='Y' for n,l in loc.items())
mapping={'IO_TYPE':'IO Type','DRIVE':'Drive','PULL_MODE':'Pull Mode','PULL_STRENGTH':'Pull Strength','BANK_VCCIO':'BankVccio'}
checked=0
for n,pr in props.items():
    for k,v in pr.items():assert pn[n][mapping[k]]==v;checked+=1
assert checked==223
stock=pins(a.upload/'evt1_x2.pin.html')
diff={n:{k:[stock[n][k],pn[n][k]] for k in pn[n] if pn[n][k]!=stock[n][k]} for n in pn if pn[n]!=stock[n]}
log=f[files[1]].read_text(errors='replace');lines=log.splitlines();w=[l for l in lines if re.search(r'\bWARN(?:ING)?\b',l,re.I)]
assert len(w)==r['output_warning_lines']==216
assert all(m in log for m in ('GowinSynthesis finish','Placement and routing completed','Bitstream generation completed','Power analysis completed'))
assert not any(re.search(r'\bERROR\b|\bFATAL\b|child process exited abnormally|unknown option|while executing',l,re.I) for l in lines)
rels=[l.split(' : ',1)[1] for l in w if 'CK3000' in l];assert len(rels)==4
res={}
txt=f[files[2]].read_text()
for n in ['Logic','Register','CLS','I/O Port','BSRAM','DSP','ADC','PRIMARY','LW','GCLK_PIN','CLKDIV','DHCE','PLLA']:
    m=re.search(r'^\s*'+re.escape(n)+r'\s*\|\s*([0-9.]+)/([0-9.]+)\s*\|\s*(\d+)%',txt,re.M);assert m,n
    res[n]={'used':int(m[1]),'total':int(m[2]),'pct':int(m[3])}
syn=dict(parse(f[files[8]])[:6]); usage=dict(syn['Resource Usage Summary'][1:]);assert int(usage['Register'])==res['Register']['used']==6064 and int(usage['BSRAM'])==res['BSRAM']['used']==37
power=dict(parse(f[files[5]])[2][1])
out={'checkpoint':'CHR-R72','owner_run_id':run,'owner_report_sha256':{n:sha(v) for n,v in f.items()},'source_pins':92,'exact_source_deltas':4,'compiler_exit_code':0,'recovery_asset':r['stock_recovery_asset'],'owner_output_metadata_only':r['artifacts'],'timing':{'paths':int(s['Numbers of Paths Analyzed']),'endpoints':int(s['Numbers of Endpoints Analyzed']),'tns_zero_rows':len(tns),'minimum_slack_ns':slacks,'unresolved_clock_relationships':rels},'pins':{'locations':len(loc),'explicit_attributes_checked':checked,'all_fields_equal_r06a':True,'stock_differences':diff},'resource':res,'power_report':power,'warning_codes':dict(collections.Counter(re.search(r'\(([A-Z]+\d+)\)',l)[1] for l in w)),'warning_total':len(w),'synthesis_primitive_counts':{k:int(usage[k]) for k in ('IBUF','OBUF','TBUF','IOBUF','Register','BSRAM')},'qualified_hardware':False,'device_calls':0}
# Compare path-stripped warning messages as a multiset, preserving all codes.
def normalized(path):
    return collections.Counter(re.sub(r'\("[^"]*":\d+\)$','',l) for l in path.read_text(errors='replace').splitlines() if re.search(r'\bWARN(?:ING)?\b',l,re.I))
previous=a.upload/'gowin.stdout(4).log'
before,after=normalized(previous),normalized(f[files[1]])
assert sum(before.values())==215 and sum((after-before).values())==5 and sum((before-after).values())==4
out['warning_comparison']={'baseline_log_sha256':sha(previous),'baseline_total':215,'new':dict(after-before),'removed':dict(before-after),'source_paths_and_line_numbers_removed':True}
print(json.dumps(out,indent=2))
