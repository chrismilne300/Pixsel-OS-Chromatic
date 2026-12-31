#!/usr/bin/env python3
import copy, json
from recovery_receipt_gate import classify,LOADER_SHA
fake='a'*64 # fabricated hash and status transcript, no hardware evidence
good={
 'loader_sha256':LOADER_SHA,'candidate_sha256':fake,'target_idcodes':['0x0001281b'],
 'mode':'SRAM_ONLY','persistent_operation_requested':False,'returncode':0,'terminated':True,'timed_out':False,
 'stderr':'','stdout':'Parse file DONE\nErase SRAM \nLoad SRAM \nafter write sram: displayReadReg 00042000\nDONE\nafter program sram: displayReadReg 00042000\n'
}
tests=[]
def test(name,changes=None,mutate=None,ok=False):
    r=copy.deepcopy(good)
    if changes:r.update(changes)
    if mutate:r['stdout']=mutate(r['stdout'])
    res=classify(r,fake)
    assert (res['classification']=='CONFIG_STATUS_REPORTED_OK_ONLY')==ok,(name,res)
    assert res['hardware_authorized'] is False and res['software_checksum_verified'] is False and res['bitstream_readback_verified'] is False
    tests.append({'fixture':name,'classification':res['classification'],'reason':res['reason']})
test('coherent synthetic status',ok=True)
test('ansi formatting',mutate=lambda x:x.replace('DONE','\x1b[32mDONE\x1b[0m'),ok=True)
test('CR progress',mutate=lambda x:x.replace('\n','\r\n'),ok=True)
test('wrong loader',{'loader_sha256':'b'*64})
test('wrong candidate',{'candidate_sha256':'b'*64})
test('multiple targets',{'target_idcodes':['0x0001281b','0x0001281b']})
test('wrong target',{'target_idcodes':['0x0001081b']})
test('flash mode',{'mode':'FLASH'})
test('persistent request',{'persistent_operation_requested':True})
test('exit failure',{'returncode':1})
test('boolean exit',{'returncode':False})
test('timeout',{'timed_out':True})
test('unconfirmed termination',{'terminated':False})
test('stderr',{'stderr':'diagnostic'})
test('zero exit but FAIL',mutate=lambda x:x+'FAIL\n')
test('no load',mutate=lambda x:x.replace('Load SRAM',''))
test('no write status',mutate=lambda x:x.replace('after write sram:', 'before write sram:'))
test('duplicate status',mutate=lambda x:x+'after program sram: displayReadReg 00042000\n')
test('DONE missing',mutate=lambda x:x.replace('00042000','00040000'))
test('software CRC skipped + hardware CRC indicator missing',mutate=lambda x:x.replace('00042000','00002000'))
test('CRC error bit with DONE',mutate=lambda x:x.replace('00042000','00042001'))
test('serial CRC error bit with DONE',mutate=lambda x:x.replace('00042000','000c2000'))
test('ECC corrected bit with DONE',mutate=lambda x:x.replace('00042000','00142000'))
test('ECC uncorrectable bit with DONE',mutate=lambda x:x.replace('00042000','00242000'))
test('edit-mode bit with DONE',mutate=lambda x:x.replace('00042000','00042080'))
test('flash operation marker',mutate=lambda x:x+'Write Flash DONE\n')
test('missing load DONE',mutate=lambda x:x.replace('\nDONE\n','\n'))
test('parse marker duplicate',mutate=lambda x:x+'Parse file DONE\n')
test('wrong status ordering',mutate=lambda x:x.replace('after write sram','SWAP').replace('after program sram','after write sram').replace('SWAP','after program sram'))
print(json.dumps({'checkpoint':'CHR-R70','fixture_kind':'synthetic only','passed':len(tests),'total':len(tests),'cases':tests,'hardware_calls':0},indent=2))
