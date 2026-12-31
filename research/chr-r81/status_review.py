#!/usr/bin/env python3
"""Offline review of existing R80A receipt; no programmer, no hardware authorization."""
from pathlib import Path
import argparse, json, re, hashlib
REQUIRED = {13:'done_final',14:'security_final',29:'init_r',30:'wakeup'}
# Preserve the existing guard; isolate the ambiguous flag instead of exempting it.
FLAGGED = {0:'configuration CRC error',1:'bad command',2:'ID verification error',3:'timeout',4:'second boot failed',5:'memory_erase (undefined polarity in vendor table)',7:'edit mode',8:'SPI program',9:'first boot failed',11:'bypass',19:'SER CRC error',20:'corrected ECC',21:'uncorrectable ECC',25:'sync retry low',26:'sync retry high',27:'decompression failure',31:'bulk erase in progress'}
def decode(value):
    if not isinstance(value,str) or re.fullmatch(r'0x[0-9a-fA-F]{8}',value) is None:
        raise ValueError('status must be an exact 32-bit hexadecimal register')
    r=int(value,16); setbits=[i for i in range(32) if (r>>i)&1]
    return {'raw':value,'set_bits':setbits,'required_missing':[REQUIRED[i] for i in REQUIRED if i not in setbits],
            'blocked_set':{str(i):FLAGGED[i] for i in FLAGGED if i in setbits},'ser_comparison_done':18 in setbits,
            'bit5_interpretation':'completion suggested by pinned third-party source, vendor polarity unspecified',
            'bulk_erase_active':31 in setbits}
def assess(raw, observed_mhz, *, silicon_revision_verified=False, actual_config_clock_verified=False, vendor_bit5_confirmed=False, vendor_clock_exception_confirmed=False):
    status=decode(raw)
    holds=[]
    if status['required_missing']:holds.append('required status bit missing')
    if status['blocked_set']:holds.append('original status mask blocked; no override in this reviewer')
    if not vendor_bit5_confirmed:holds.append('vendor/exact-device bit5 qualification pending')
    if not silicon_revision_verified:holds.append('physical silicon revision not verified by shared ID')
    if not actual_config_clock_verified:holds.append('reported scan clock is not a verified configuration clock')
    if observed_mhz<15 and not vendor_clock_exception_confirmed:holds.append('reported clock below documented A-version configuration minimum')
    holds.append('stock SRAM rehearsal and recovery not performed')
    holds.append('custom electrical and recovery qualifications incomplete')
    return {'status':status,'reported_scan_clock_mhz':observed_mhz,'documented_a_version_config_min_mhz':15,
            'holds':holds,'hardware_authorized':False,'device_calls':0}
def selftest():
    base=0x70026020
    fmt=lambda n:f'0x{n:08X}'
    tests=[]
    tests.append(decode(fmt(base))['blocked_set']=={'5':FLAGGED[5]})
    tests.append(decode(fmt(base))['required_missing']==[])
    tests.append(decode(fmt(base))['set_bits']==[5,13,14,17,28,29,30])
    for b in REQUIRED:tests.append(REQUIRED[b] in decode(fmt(base&~(1<<b)))['required_missing'])
    for b in FLAGGED:tests.append(str(b) in decode(fmt(base|(1<<b)))['blocked_set'])
    for bad in ['', '70026020','0x7002602','0x070026020','0xXYZ00000',None,0x70026020]:
        try:decode(bad);tests.append(False)
        except ValueError:tests.append(True)
    tests.append(not assess(fmt(base),1.33)['hardware_authorized'])
    tests.append(not assess(fmt(base&~(1<<5)),15, silicon_revision_verified=True,actual_config_clock_verified=True,vendor_bit5_confirmed=True,vendor_clock_exception_confirmed=True)['hardware_authorized'])
    tests.append(not assess(fmt(base|(1<<31)),1.33)['hardware_authorized'])
    tests.append(any('below documented' in s for s in assess(fmt(base),1.33)['holds']))
    assert all(tests)
    return f'PASS {sum(tests)}/{len(tests)}'
def main():
    p=argparse.ArgumentParser();p.add_argument('receipt');p.add_argument('--output',required=True);a=p.parse_args()
    raw=Path(a.receipt).read_bytes();q=json.loads(raw)
    assert q['checkpoint']=='CHR-R80A' and q['actual_target_id']=='0x0001281B' and q['actual_usercode']=='0x1337D00D'
    assert q['status']=='HOLD_BEFORE_STOCK_LOAD' and not q['stock_programming_attempted']
    result=assess(q['raw_status'],1.33)
    result.update(checkpoint='CHR-R81',source_receipt_sha256=hashlib.sha256(raw).hexdigest(),offline_selftest=selftest())
    Path(a.output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
