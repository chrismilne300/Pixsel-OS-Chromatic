#!/usr/bin/env python3
"""Offline, synthetic transcript classifier for future SRAM-only diagnostics.
No subprocess, USB, programmer, file loading or recovery action.
Status acceptance is NOT bitstream readback or hardware authorization.
"""
import re
LOADER_SHA='8303ef37244ae860e07990c5daacc84311bf394715d03481b5367af258642e28'
TARGET='0x0001281b'
DONE=1<<13
CRC_COMPARISON=1<<18
# GW5A-25 TN711 table 6 plus v1.2.0 upstream labels. Conservatively stop
# on either boot-failure flag, SPI/edit mode, CRC, ECC or decompression flags.
BAD=(1<<0)|(1<<1)|(1<<2)|(1<<3)|(1<<4)|(1<<7)|(1<<8)|(1<<9)|(1<<19)|(1<<20)|(1<<21)|(1<<27)
ANSI=re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')
def classify(receipt,expected_candidate_sha):
    def reject(reason):return {'classification':'REJECT_OR_REVIEW','reason':reason,'software_checksum_verified':False,'bitstream_readback_verified':False,'hardware_authorized':False}
    if not re.fullmatch('[0-9a-f]{64}',expected_candidate_sha):return reject('invalid approved-local-file hash field')
    if receipt.get('loader_sha256')!=LOADER_SHA:return reject('loader fingerprint mismatch')
    if receipt.get('candidate_sha256')!=expected_candidate_sha:return reject('candidate fingerprint mismatch')
    if receipt.get('target_idcodes')!=[TARGET]:return reject('target not unambiguously one GW5A-25')
    if receipt.get('mode')!='SRAM_ONLY' or receipt.get('persistent_operation_requested') is not False:return reject('operation scope invalid')
    if type(receipt.get('returncode')) is not int or receipt['returncode']!=0 or receipt.get('terminated') is not True or receipt.get('timed_out') is not False:return reject('process failure or unknown termination')
    if not isinstance(receipt.get('stdout'),str) or receipt.get('stderr')!='':return reject('missing output or nonempty stderr')
    out=ANSI.sub('',receipt['stdout']).replace('\r','\n')
    if re.search(r'\b(?:FAIL(?:ED|URE)?|ERROR|TIMEOUT)\b',out,re.I):return reject('failure/error text')
    if re.search(r'\b(?:write flash|erase flash|program flash|SPI FLASH directly)\b',out,re.I):return reject('persistent operation marker')
    if len(re.findall(r'\bParse file\s+DONE\b',out))!=1 or len(re.findall(r'\bErase SRAM\b',out))!=1 or len(re.findall(r'\bLoad SRAM\b',out))<1:return reject('required parse/erase/load markers missing or repeated')
    status={}
    for prefix in ('after write sram','after program sram'):
        vals=re.findall(r'^'+prefix+r': displayReadReg ([0-9a-fA-F]{8})\s*$',out,re.M)
        if len(vals)!=1:return reject('missing or duplicate '+prefix+' status')
        status[prefix]=int(vals[0],16)
        sw=status[prefix]
        if not sw&DONE:return reject('DONE_FINAL absent')
        if sw&BAD:return reject('configuration status flags require review')
        if not sw&CRC_COMPARISON:return reject('hardware CRC-comparison indicator absent')
    if out.index('after write sram:')>out.index('after program sram:'):return reject('status phase order invalid')
    if not re.search(r'\bDONE\b',out.split('after write sram:',1)[1].split('after program sram:',1)[0]):return reject('write success marker absent')
    # Loader intentionally skips software checksum on all GW5A targets.
    return {'classification':'CONFIG_STATUS_REPORTED_OK_ONLY','reason':'status flags and bounded process receipt match policy; not software checksum or independent readback','status_words':{k:f'{v:08x}' for k,v in status.items()},'hardware_crc_comparison_indicator':True,'software_checksum_verified':False,'bitstream_readback_verified':False,'hardware_authorized':False}

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('expected_sha256');a=p.parse_args()
    print(json.dumps(classify(json.loads(a.receipt.read_text()),a.expected_sha256),indent=2))
