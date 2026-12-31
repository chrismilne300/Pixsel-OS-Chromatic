#!/usr/bin/env python3
"""Offline source inspection and bounded policy-model tests, not HDL simulation."""
import hashlib, json, re, itertools, sys
from pathlib import Path
src=Path(sys.argv[1]); manifest=json.loads(Path(sys.argv[2]).read_text())
paths={"polling_master_8_16.v":src/"polling_master_8_16.v","tlv320_init.v":src/"tlv320_init.v","i2c_master_8_16.sv":src/"i2c_master_8_16.sv","aud_system_top_8_16.sv":Path(sys.argv[3])}
provenance={}
for n,p in paths.items():
    raw=p.read_bytes(); digest=hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest()
    for target in ['stock','fork_reference']:
        entry=next(f for f in manifest['targets'][target]['inputs'] if f['path'].endswith('/'+n))
        assert (len(raw),digest)==(entry['size'],entry['sha1']),(target,n,digest)
    provenance[n]={'git_blob':digest,'sha256':hashlib.sha256(raw).hexdigest(),'size':len(raw)}
def clean(p):return re.sub(r'//[^\n]*|/\*.*?\*/','',p.read_text(),flags=re.S)
poll=clean(paths['polling_master_8_16.v']); master=clean(paths['i2c_master_8_16.sv']); codec=clean(paths['tlv320_init.v']); audio=clean(paths['aud_system_top_8_16.sv'])
cases=dict(re.findall(r'^\s*(S_\w+):\s*(.*?)(?=^\s*S_\w+:|^\s*endcase)',poll,re.M|re.S))
assert len(cases)==16
def assignments(code,reg):return [re.sub(r'\s+','',v) for v in re.findall(r'\b'+reg+r'\s*<=\s*([^;]+);',code)]
def compact(s):return re.sub(r'\s+','',s)
# Every register target assignment is a literal device symbol, never UART data.
assert set(assignments(poll,'i2c_device_address'))=={'CODEC','PMIC','TEMP'}
assert set(assignments(codec,'i2c_device_address'))=={"'d0","7'h18"}
assert assignments(codec,'i2c_read_write')==["'d0","'d0"]
# Collect each PMIC transaction preparation and validate fixed direction/address.
pmic=[]
for state,body in cases.items():
    if 'PMIC' not in assignments(body,'i2c_device_address'):continue
    # S_WATCHDOG contains an alternative TEMP branch; split at else begin.
    if state=='S_WATCHDOG': body=body[body.index('state <= S_CHARGEWRITE'):]
    assert assignments(body,'i2c_device_address')==['PMIC']
    r=assignments(body,'i2c_read_write'); a=assignments(body,'i2c_register_address')
    assert len(r)==len(a)==1
    pmic.append({'preparation_state':state,'direction':r[0],'register':a[0],'data_expressions':assignments(body,'i2c_mosi_data')})
assert { (x['direction'],x['register']) for x in pmic}=={("'d1","8'd08"),("'d1","8'd09"),("'d1","8'd00"),("1'b0","8'h05"),("1'b0","8'h02"),("1'b1","8'h02")}
assert len(pmic)==7
# Mute appears once in module input declaration and once in one codec state.
assert len(re.findall(r'\bmute\b',poll))==2
m=cases['S_HP_SWPWRDOWN']
assert 'if(mute)' in compact(m)
assert assignments(m,'i2c_device_address')==['CODEC']
assert assignments(m,'i2c_register_address')==["8'h2E"]
assert assignments(m,'i2c_read_write')==["'d0"]
assert assignments(m,'i2c_mosi_data')==["8'h80","8'h00"]
assert 'mute' not in ''.join(v for k,v in cases.items() if k!='S_HP_SWPWRDOWN')
# At launch and at completed read these exact native expressions implement policy.
assert "(!temperature_valid||temperature_age>=TEMP_MAX_AGE_CYCLES||$signed(temperature)<8'sd15)?CHARGE_COLD:CHARGE_WARM;" in compact(poll)
assert "temperature_valid<=!i2c_transaction_error;" in compact(cases['S_TEMPREAD'])
assert "i2c_mosi_data<=i2c_transaction_error?CHARGE_COLD:($signed(i2c_miso_data[15:8])<8'sd15?CHARGE_COLD:CHARGE_WARM);" in compact(cases['S_TEMPREAD'])
assert assignments(cases['S_CHARGEWRITE'],'i2c_mosi_data')==['requested_current']
assert "if(!i2c_transaction_error)chargeCurrent<=i2c_miso_data[7:0];" in compact(cases['S_CHARGEREAD'])
assert len(re.findall(r'\bchargeCurrent\b',poll))==3 # output, reset, telemetry
# Source evidence: transaction snapshot in idle, failure propagation, timeout.
for token in ['_saved_read_write=read_write;','_saved_register_address=register_address;','_saved_device_address={device_address,1\'b0};','_saved_mosi_data=mosi_data;','if(busy&&transaction_age==TIMEOUT_CYCLES-1)begin_transaction_error=1;_state=S_IDLE;_busy=0;']:
    assert token in compact(master),token
assert 'if(last_acknowledge==1)' in compact(master) and '_transaction_error=1;_serial_data=0;_state=S_SEND_STOP;' in compact(master)
assert ".mute(software_mute)" in compact(audio)
assert "i2c_device_address=tlv320_init_done?pol_i2c_device_address:tlv320_i2c_device_address;" in compact(audio)
assert "if(!version_settle[2])has_tempsensor<=!version_sync[1];" in compact(audio)
assert "enable(tlv320_init_done&&version_settle[2])" in compact(audio)
# Exhaustive bounded *model* of signed integer-temperature and error/age policy.
def signed(x):return x if x<128 else x-256
def current(sensor,valid,age,x):return 'legacy' if not sensor else ('cold' if not valid or age>=16777216 or signed(x)<15 else 'warm')
def completed(err,x):return 'cold' if err or signed(x)<15 else 'warm'
launch_count=complete_count=0
for sensor,valid,age,x in itertools.product([0,1],[0,1],[0,16777215,16777216,16777217],range(256)):
    q=current(sensor,valid,age,x)
    # Independent expected sets avoid repeating signed comparison.
    expected='legacy' if not sensor else ('warm' if valid and age<16777216 and 15<=x<=127 else 'cold')
    assert expected==q
    launch_count+=1
for err,x in itertools.product([0,1],range(256)):
    assert completed(err,x)==('warm' if not err and 15<=x<=127 else 'cold')
    complete_count+=1
print(json.dumps({'provenance':provenance,'polling_states':len(cases),'pmic_preparations':pmic,'source_mute_references':2,
    'model_launch_cases':launch_count,'model_completed_read_cases':complete_count,'model_scope':'independent Python policy truth table, not a simulation or proof of the compiled I2C timing',
    'unresolved':['physical VERSION_DET and temperature sensor presence','I2C signal levels and recovery from a held bus','actual transaction launch/age boundary timing','write ACK and readback not independently verified on device','revision-specific physical charge policy','R81 JTAG/status/recovery hold']},indent=2))
