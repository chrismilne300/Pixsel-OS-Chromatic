#!/usr/bin/env python3
"""Compare two existing Gowin power estimate HTML files; no device or compiler access."""
import argparse, hashlib, json
from decimal import Decimal
from pathlib import Path
from lxml import html

def parse(path, expected_run, expected_total, expected_sha):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==expected_sha, "report fingerprint mismatch"
    doc=html.fromstring(raw)
    def rows(section):
        anchors=doc.xpath(f'//a[@name="{section}"]')
        assert len(anchors)==1, f'missing/duplicate section {section}'
        table=anchors[0].xpath('following::table[1]')[0]
        return [[' '.join(c.text_content().split()) for c in r.xpath('./th|./td')] for r in table.xpath('.//tr')]
    def keyed(section):
        data=rows(section)
        assert all(len(r)==2 for r in data)
        result=dict(data)
        assert len(result)==len(data)
        return result
    meta=keyed('Message')
    assert expected_run in meta['Design File'], 'wrong report/run'
    assert meta['Tool Version']=='V1.9.12.04 (64-bit)'
    assert meta['Part Number']=='GW5A-EV25UG256CC1/I0' and meta['Device Version']=='A'
    settings=keyed('Configure_Info')
    assert settings['Ambient Temperature']=='25.000'
    assert settings['Related Vcd File']==settings['Related Saif File']==''
    assert settings['Board Thermal Model']=='None'
    totals={k:Decimal(v) for k,v in keyed('Power_Info').items()}
    assert totals['Total Power (mW)']==Decimal(expected_total)
    assert abs(totals['Total Power (mW)']-totals['Dynamic Power (mW)']-totals['Quiescent Power (mW)'])<=Decimal('.001')
    thermal={k:Decimal(v) for k,v in keyed('Thermal_Info').items()}
    rails=rows('Supply_Summary')
    assert rails[0]==['Voltage Source','Voltage','Dynamic Current(mA)','Quiescent Current(mA)','Power(mW)']
    assert all(len(r)==5 for r in rails[1:]) and len(rails)==6
    supplies={r[0]:dict(zip(rails[0][1:],[Decimal(x) for x in r[1:]])) for r in rails[1:]}
    assert set(supplies)=={'VCC','VCCX','VCCIO18','VCCIO33','VCCLDO'}
    assert abs(sum(v['Power(mW)'] for v in supplies.values())-totals['Total Power (mW)'])<=Decimal('.005')
    for r,v in supplies.items():
        assert abs(v['Voltage']*(v['Dynamic Current(mA)']+v['Quiescent Current(mA)'])-v['Power(mW)'])<=Decimal('.005'), r
    clocks=rows('By_Clock_Domain')
    assert clocks[0]==['Clock Domain','Clock Frequency(Mhz)','Total Dynamic Power(mW)']
    domains={r[0]:dict(zip(clocks[0][1:],[Decimal(n) for n in r[1:]])) for r in clocks[1:]}
    assert len(domains)==len(clocks)-1
    # Never retain machine-local paths.
    return {'sha256':hashlib.sha256(raw).hexdigest(),'tool':meta['Tool Version'],'part':meta['Part Number'],'version':meta['Device Version'],'settings':settings,'totals':totals,'thermal':thermal,'supplies':supplies,'domains':domains}

def compare(stock,candidate):
    assert stock['settings']==candidate['settings']
    assert set(stock['domains'])==set(candidate['domains'])
    out={'checkpoint':'CHR-R81','scope':'existing tool estimates only, not actual board measurements',
         'stock':stock,'candidate':candidate,'settings_equal':True,'frequency_domains_equal':all(stock['domains'][k]['Clock Frequency(Mhz)']==candidate['domains'][k]['Clock Frequency(Mhz)'] for k in stock['domains'])}
    assert out['frequency_domains_equal']
    out['delta']={'total_mw':candidate['totals']['Total Power (mW)']-stock['totals']['Total Power (mW)'],
                  'dynamic_mw':candidate['totals']['Dynamic Power (mW)']-stock['totals']['Dynamic Power (mW)'],
                  'junction_c':candidate['thermal']['Junction Temperature']-stock['thermal']['Junction Temperature'],
                  'rail_mw':{r:candidate['supplies'][r]['Power(mW)']-stock['supplies'][r]['Power(mW)'] for r in stock['supplies']},
                  'rail_total_current_ma':{r:sum(candidate['supplies'][r][k]-stock['supplies'][r][k] for k in ['Dynamic Current(mA)','Quiescent Current(mA)']) for r in stock['supplies']},
                  'clock_dynamic_mw':{r:candidate['domains'][r]['Total Dynamic Power(mW)']-stock['domains'][r]['Total Dynamic Power(mW)'] for r in stock['domains']}}
    out['delta']['total_percent']=(out['delta']['total_mw']/stock['totals']['Total Power (mW)']*100).quantize(Decimal('.01'))
    out['physical_power_qualified']=False;out['hardware_calls']=0
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('stock');p.add_argument('candidate');p.add_argument('--output',required=True);a=p.parse_args()
    result=compare(parse(a.stock,'R04B-20261231-173310-9290e84e','182.665','4117237d5db995ab35a1b1141ab05a39d2ce391f6f11ee6d1e7c9288a09361bd'),parse(a.candidate,'R09-20261231-212551-fc99b895','157.574','3f29b92726374426015d38890a782bc3dac6b0eef5bff13043d5bf3b661d3419'))
    Path(a.output).write_text(json.dumps(result,indent=2,default=str)+'\n')
    print(json.dumps(result['delta'],indent=2,default=str))
if __name__=='__main__':main()
