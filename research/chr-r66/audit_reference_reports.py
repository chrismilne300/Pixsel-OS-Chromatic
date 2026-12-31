#!/usr/bin/env python3
"""Independent audit of paired R04B stock and R05 reference reports, no programming."""
import argparse, collections, hashlib, json, re, sys
from pathlib import Path
for d in ('r65_evidence','chr-r65'):
    candidate=Path(__file__).resolve().parents[1]/d
    if (candidate/'parse_html_tables.py').is_file():
        sys.path.insert(0,str(candidate))
        break
from parse_html_tables import parse
p=argparse.ArgumentParser()
p.add_argument('report_dir',type=Path)
p.add_argument('constraint_dir',type=Path)
a=p.parse_args()
def sha(x): return hashlib.sha256(x.read_bytes()).hexdigest()
def blob(x):
    b=x.read_bytes()
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
cst=a.constraint_dir/'evt1_x2.cst'; sdc=a.constraint_dir/'evt1_x2.sdc'
assert blob(cst)=='5c1cf065cfa0b4c3a72de0050db7cfdbc7e2cc6c'
assert blob(sdc)=='66a8415cb6226958e4d9f22a5294b1090c0f7972'
loc={}; props={}
for line in cst.read_text().splitlines():
    line=line.split('//')[0].strip()
    m=re.fullmatch(r'IO_LOC\s+"([^"]+)"\s+([^;]+);',line)
    if m:
        assert m[1] not in loc
        loc[m[1]]=m[2].strip()
    m=re.fullmatch(r'IO_PORT\s+(?:"([^"]+)"|(\S+))\s+(.+?);',line)
    if m: props.setdefault(m[1] or m[2],{}).update(dict(re.findall(r'(\w+)=([^\s;]+)',m[3])))
assert len(loc)==len(set(loc.values()))==125
mapping={'IO_TYPE':'IO Type','DRIVE':'Drive','PULL_MODE':'Pull Mode','PULL_STRENGTH':'Pull Strength','BANK_VCCIO':'BankVccio'}
def gather(reference):
    def f(stem,ext): return a.report_dir/(stem+('(1)' if reference else '')+ext)
    pp=f('evt1_x2.pin','.html'); tp=f('evt1_x2_tr_content','.html'); rp=f('evt1_x2.rpt','.txt'); pw=f('evt1_x2.power','.html')
    tbl=parse(tp); head=dict(tbl[0][1]); sta=dict(tbl[1][1])
    assert head['Tool Version']=='V1.9.12.04 (64-bit)' and head['Part Number']=='GW5A-EV25UG256CC1/I0' and head['Device Version']=='A'
    run=re.search(r'ChromaticDiagnostics\\(R0[45][^\\]+)\\',head['Design File'])[1]
    assert run.startswith('R05-' if reference else 'R04B-')
    raw=parse(pp); assert run in dict(raw[0][1])['Design File']
    cols=raw[1][1][0]; rows={r[0]:dict(zip(cols,r)) for r in raw[1][1][1:]}
    assert len(rows)==len(raw[1][1])-1==125 and set(loc)==set(rows)
    assert all(l==rows[n]['Loc./Bank'].split('/')[0] and rows[n]['Constraint']=='Y' for n,l in loc.items())
    checked=0
    for n,prop in props.items():
        for k,v in prop.items():
            assert v==rows[n][mapping[k]],(n,k,v,rows[n][mapping[k]])
            checked+=1
    assert checked==223
    r=rp.read_text(); assert run in r
    power=parse(pw); assert run in dict(power[0][1])['Design File']
    res={}
    for name in ['Logic','Register','CLS','I/O Port','BSRAM','DSP','ADC','PRIMARY','LW','GCLK_PIN','CLKDIV','DHCE','PLLA']:
        m=re.search(r'^\s*'+re.escape(name)+r'\s*\|\s*([0-9.]+)/([0-9.]+)\s*\|\s*(\d+)%',r,re.M)
        assert m,name
        res[name]={'used':float(m[1]),'total':float(m[2]),'reported_pct':int(m[3])}
    tns=tbl[4][1][1:]; assert len(tns)==22
    types=['setup','hold','recovery','removal','minimum_pulse_width']
    paths={kind:tbl[i][1][1:] for i,kind in zip(range(5,10),types)}
    minslack={kind:min(float(r[1]) for r in entries) for kind,entries in paths.items()}
    neg={kind:[{'slack_ns':float(r[1]),'from':r[2],'to':r[3],'from_clock':r[4],'to_clock':r[5]} for r in entries if float(r[1])<0] for kind,entries in paths.items() if kind!='minimum_pulse_width'}
    log=a.report_dir/('gowin.stdout(2).log' if reference else 'gowin.stdout(1).log')
    lines=log.read_text(errors='replace').splitlines()
    w=[l for l in lines if re.search(r'\bWARN(?:ING)?\b',l,re.I)]
    errors=[l for l in lines if re.search(r'\bERROR\b|\bFATAL\b|child process exited abnormally|unknown option|while executing',l,re.I)]
    assert run in '\n'.join(lines) and all(any(marker in l for l in lines) for marker in ['GowinSynthesis finish','Placement and routing completed','Bitstream generation completed','Power analysis completed'])
    codes=collections.Counter(re.search(r'\(([A-Z]+[0-9]+)\)',l)[1] for l in w)
    rels=sorted(l.split(' : ',1)[1] for l in w if 'CK3000' in l)
    hashes={x.name:sha(x) for x in [pp,tp,rp,pw,log,f('evt1_x2.rpt','.html'),f('evt1_x2.tr','.html'),f('evt1_x2_tr_cata','.html')]}
    if reference:
        for suffix in ['.tr','.pr','.timing_paths']:
            x=a.report_dir/('evt1_x2'+suffix); hashes[x.name]=sha(x)
    return {'reports_sha256':hashes,'resource':res,'power_mw':float(dict(power[2][1])['Total Power (mW)']),'paths_analyzed':int(sta['Numbers of Paths Analyzed']),'endpoints_analyzed':int(sta['Numbers of Endpoints Analyzed']),'setup_violated_endpoints':int(sta['Numbers of Setup Violated Endpoints']),'hold_violated_endpoints':int(sta['Numbers of Hold Violated Endpoints']),'tns_rows_total':len(tns),'tns_nonzero':[{'clock':r[0],'type':r[1],'tns_ns':float(r[2]),'endpoints':int(r[3])} for r in tns if float(r[2])!=0 or int(r[3])!=0],'min_reported_slack_ns':minslack,'negative_detail_paths':neg,'fmax':{r[1]:{'constraint':r[2],'actual':r[3]} for r in tbl[3][1][1:]},'pin_locations_match':len(loc),'pin_properties_match':checked,'warning_lines':len(w),'error_lines':len(errors),'warning_codes':dict(sorted(codes.items())),'unresolved_clock_relationships':rels},rows
stock,st=gather(False); ref,fr=gather(True)
diff=[{'port':n,'field':k,'stock':v,'reference':fr[n][k]} for n,r in sorted(st.items()) for k,v in r.items() if v!=fr[n][k]]
assert stock['warning_lines']==211 and ref['warning_lines']==213 and stock['error_lines']==ref['error_lines']==0
assert all(v>0 for v in stock['min_reported_slack_ns'].values())
assert ref['setup_violated_endpoints']==2 and ref['hold_violated_endpoints']==0 and ref['tns_nonzero']==[{'clock':'xclk2','type':'Setup','tns_ns':-0.03,'endpoints':2}]
assert len(ref['negative_detail_paths']['recovery'])==2 and ref['min_reported_slack_ns']['recovery']==-0.015 
assert not stock['tns_nonzero']
output={'checkpoint':'CHR-R66','reference_target':'GW5A-EV25UG256CC1/I0 A','tool':'V1.9.12.04 (64-bit)','constraints':{'cst_git_blob':blob(cst),'sdc_git_blob':blob(sdc)},'stock':stock,'reference':ref,'pin_report_field_differences':diff,'warnings_code_delta':{k:ref['warning_codes'].get(k,0)-stock['warning_codes'].get(k,0) for k in sorted(set(stock['warning_codes'])|set(ref['warning_codes'])) if ref['warning_codes'].get(k,0)!=stock['warning_codes'].get(k,0)},'new_unresolved_clock_relationships':sorted(set(ref['unresolved_clock_relationships'])-set(stock['unresolved_clock_relationships'])),'resource_used_delta':{k:ref['resource'][k]['used']-r['used'] for k,r in stock['resource'].items()},'power_delta_mw':round(ref['power_mw']-stock['power_mw'],3),'qualification':{'reference_compilation':'PASS','pin_constraint_comparison':'PASS','reference_sta':'FAIL','hardware_deployment':'BLOCKED','cdc_review':'OPEN','external_bus_assumptions':'OPEN','bitstreams_independently_read_back':False,'device_calls':0,'firmware_loaded':False}}
print(json.dumps(output,indent=2))
