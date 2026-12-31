#!/usr/bin/env python3
"""Independent audit of R04B, R05 and R06A reports, no programming."""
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
def gather(index):
    suffix=['','(1)','(2)'][index]
    def f(stem,ext): return a.report_dir/(stem+suffix+ext)
    pp=f('evt1_x2.pin','.html'); tp=f('evt1_x2_tr_content','.html'); rp=f('evt1_x2.rpt','.txt'); pw=f('evt1_x2.power','.html')
    tbl=parse(tp); head=dict(tbl[0][1]); sta=dict(tbl[1][1])
    assert head['Tool Version']=='V1.9.12.04 (64-bit)' and head['Part Number']=='GW5A-EV25UG256CC1/I0' and head['Device Version']=='A'
    run=re.search(r'ChromaticDiagnostics\\(R0[456][^\\]+)\\',head['Design File'])[1]
    assert run.startswith(['R04B-','R05-','R06A-'][index])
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
    log=a.report_dir/['gowin.stdout(1).log','gowin.stdout(2).log','gowin.stdout(4).log'][index]
    lines=log.read_text(errors='replace').splitlines()
    w=[l for l in lines if re.search(r'\bWARN(?:ING)?\b',l,re.I)]
    errors=[l for l in lines if re.search(r'\bERROR\b|\bFATAL\b|child process exited abnormally|unknown option|while executing',l,re.I)]
    assert run in '\n'.join(lines) and all(any(marker in l for l in lines) for marker in ['GowinSynthesis finish','Placement and routing completed','Bitstream generation completed','Power analysis completed'])
    codes=collections.Counter(re.search(r'\(([A-Z]+[0-9]+)\)',l)[1] for l in w)
    rels=sorted(l.split(' : ',1)[1] for l in w if 'CK3000' in l)
    hashes={x.name:sha(x) for x in [pp,tp,rp,pw,log,f('evt1_x2.rpt','.html'),f('evt1_x2.tr','.html'),f('evt1_x2_tr_cata','.html')]}
    if index==1:
        for extension in ['.tr','.pr','.timing_paths']:
            x=a.report_dir/('evt1_x2'+extension); hashes[x.name]=sha(x)
    if index==2:
        for extension in ['.tr','.timing_paths']:
            x=a.report_dir/('evt1_x2(1)'+extension); hashes[x.name]=sha(x)
    return {'reports_sha256':hashes,'resource':res,'power_mw':float(dict(power[2][1])['Total Power (mW)']),'paths_analyzed':int(sta['Numbers of Paths Analyzed']),'endpoints_analyzed':int(sta['Numbers of Endpoints Analyzed']),'setup_violated_endpoints':int(sta['Numbers of Setup Violated Endpoints']),'hold_violated_endpoints':int(sta['Numbers of Hold Violated Endpoints']),'tns_rows_total':len(tns),'tns_nonzero':[{'clock':r[0],'type':r[1],'tns_ns':float(r[2]),'endpoints':int(r[3])} for r in tns if float(r[2])!=0 or int(r[3])!=0],'min_reported_slack_ns':minslack,'negative_detail_paths':neg,'fmax':{r[1]:{'constraint':r[2],'actual':r[3]} for r in tbl[3][1][1:]},'pin_locations_match':len(loc),'pin_properties_match':checked,'warning_lines':len(w),'error_lines':len(errors),'warning_codes':dict(sorted(codes.items())),'unresolved_clock_relationships':rels},rows
stock,st=gather(0); ref,fr=gather(1); identity,ir=gather(2)
def diff(a,b):
    return [{'port':n,'field':k,'before':v,'after':b[n][k]} for n,r in sorted(a.items()) for k,v in r.items() if v!=b[n][k]]
assert stock['warning_lines']==211 and ref['warning_lines']==213 and identity['warning_lines']==215
assert stock['error_lines']==ref['error_lines']==identity['error_lines']==0
assert all(v>0 for v in identity['min_reported_slack_ns'].values())
assert identity['setup_violated_endpoints']==identity['hold_violated_endpoints']==0
assert not identity['tns_nonzero']
assert not any(identity['negative_detail_paths'].values())
assert not diff(fr,ir)
assert all(v["actual"].endswith('(MHz)') and v["constraint"].endswith('(MHz)') and float(v["actual"].split('(')[0])>=float(v["constraint"].split('(')[0]) for v in identity['fmax'].values())
original=sdc.read_bytes(); lines=original.splitlines(keepends=True)
assert lines[50].startswith(b'set_multicycle_path -setup') and lines[51].startswith(b'set_multicycle_path -hold') and all(b'CART_DIN_r1_*' in l for l in lines[50:52])
patched=b''.join(lines[:50]+lines[52:])
assert hashlib.sha256(patched).hexdigest()=='6ed9579d50452635cd4f19c023294e639fd08ce9cb0ccad55a5007403b35b384'
assert hashlib.sha1(b'blob '+str(len(patched)).encode()+b'\0'+patched).hexdigest()=='5c680f5e4d4588da09de56479ee6683016093302'
def res_delta(a,b):return {k:b['resource'][k]['used']-r['used'] for k,r in a['resource'].items()}
def warn_delta(a,b):return {k:b['warning_codes'].get(k,0)-a['warning_codes'].get(k,0) for k in sorted(set(a['warning_codes'])|set(b['warning_codes'])) if b['warning_codes'].get(k,0)!=a['warning_codes'].get(k,0)}
output={'checkpoint':'CHR-R68','target':'GW5A-EV25UG256CC1/I0 A','tool':'V1.9.12.04 (64-bit)','constraints':{'cst_git_blob':blob(cst),'original_sdc_git_blob':blob(sdc),'isolated_sdc_git_blob':'5c680f5e4d4588da09de56479ee6683016093302','isolated_sdc_removed_original_lines':[51,52]},'stock':stock,'reference':ref,'identity':identity,'pin_fields_stock_to_identity':diff(st,ir),'pin_fields_reference_to_identity':diff(fr,ir),'warnings_code_delta_reference_to_identity':warn_delta(ref,identity),'unresolved_clocks_removed_vs_reference':sorted(set(ref['unresolved_clock_relationships'])-set(identity['unresolved_clock_relationships'])),'unresolved_clocks_added_vs_reference':sorted(set(identity['unresolved_clock_relationships'])-set(ref['unresolved_clock_relationships'])),'resource_used_delta_stock_to_identity':res_delta(stock,identity),'resource_used_delta_reference_to_identity':res_delta(ref,identity),'qualification':{'identity_compilation':'PASS','reported_sta':'PASS','explicit_pin_constraints':'PASS','synthesized_netlist_isolation':'OPEN_NETLIST_NOT_RECEIVED','hardware_deployment':'BLOCKED','cdc_review':'OPEN','external_bus_assumptions':'OPEN','bitstreams_independently_read_back':False,'device_calls':0,'firmware_loaded':False}}
print(json.dumps(output,indent=2))
