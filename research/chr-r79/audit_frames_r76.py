#!/usr/bin/env python3
"""Exact-file offline structure and CRC-16/ARC audit of the stock and R76 GW5A-25 streams.
No configuration, device, programmer, generated data, or writes.
Only empirically validated record classes are marked CRC checked.
"""
import argparse, hashlib, json, re, sys
from pathlib import Path
for name in ('r73_evidence','chr-r73'):
    parent=Path(__file__).resolve().parents[1]/name
    if (parent/'inspect_fs.py').is_file():
        sys.path.insert(0,str(parent)); break
from inspect_fs import read_exact, inspect, require, sha

# Independent bitwise table for standard CRC-16/ARC:
# reflected poly 0xa001; init=0; no final XOR. Public Apicula bslib.py
# writer illustrates row carry and little-endian stored CRC; its reader
# deliberately skips GW5A CRC assertions. This audit is an empirical
# exact-file validation with a four-line preamble for these two files only.
def crc_arc(data):
    return _crc_arc(data)
def _table():
    result=[]
    for i in range(256):
        c=i
        for _ in range(8):
            c=(c>>1)^(0xa001 if c&1 else 0)
        result.append(c)
    return tuple(result)
CRC_TABLE=_table()
def _crc_arc(data):
    c=0
    for b in data:
        c=(c>>8)^CRC_TABLE[(c^b)&255]
    return c
def rows(raw):
    out=[]
    for ln in raw.splitlines():
        if not ln or ln.startswith(b'/'): continue
        require(len(ln)%8==0 and re.fullmatch(rb'[01]+',ln) is not None,'malformed bit row')
        out.append(int(ln,2).to_bytes(len(ln)//8,'big'))
    return out
def crc_row(body, prefix, crc_bytes):
    require(len(crc_bytes)==2,'invalid CRC width')
    return crc_arc(prefix+body)==int.from_bytes(crc_bytes,'little')
def check_frames(seq,prefix,width):
    for ix,row in enumerate(seq):
        require(len(row)==width and row[-6:]==b'\xff'*6,f'invalid frame layout at {ix}')
        require(crc_row(row[:-8],prefix,row[-8:-6]),f'CRC mismatch in frame {ix}')
        prefix=row[-6:]
    return prefix
def check_end(row,prefix):
    require(len(row)==20 and row[:-2]==b'\xff'*18 and crc_row(row[:-2],prefix,row[-2:]),'bad block terminator')
def check_image(r, usercode):
    require(len(r)>11084 and r[3]==b'\xa5\xc3','missing sync')
    hdr=r[:12]
    require([len(v) for v in hdr]==[20,12,2,2,8,8,8,8,4,8,4,4],'unexpected header shape')
    require(hdr[4]==bytes.fromhex('060000000001281b') and hdr[9][0]==0xd2 and hdr[11][:2]==bytes.fromhex('3b80'),'unexpected header records')
    count=int.from_bytes(hdr[11][2:],'big')
    require(count==11072,'unexpected main-frame count')
    grid=r[12:12+count]; foot=r[12+count:]
    prefix=b''.join(v for j,v in enumerate(hdr) if j>=4 and j!=9)
    prefix=check_frames(grid,prefix,67)
    check_end(foot[0],prefix)
    require(foot[1]==bytes.fromhex('6a000000000000ff') and foot[2]==bytes.fromhex('6d000000')+b'\xff'*16,'unexpected slot start')
    slots=[]
    for idx,expected in [(3,1),(5,5),(7,8)]:
        sel,rec=foot[idx:idx+2]
        require(len(sel)==8 and sel[0]==0x6a and sel[-1]==expected and rec[:3]==bytes.fromhex('6b8000'),'invalid slot')
        require(len(rec)==4+rec[3]+18 and rec[-16:]==b'\xff'*16,'invalid slot size')
        # The first slot's seed is not recovered. In these files its record
        # is identical to the exact stock file. Later slots follow 2 FF seed.
        if idx!=3:require(crc_row(sel+rec[:-18],b'\xff'*2,rec[-18:-16]),'slot CRC mismatch')
        slots.append(sel+rec)
    prefix=b'\xff'*2
    j=9
    blocks=[]
    while j<len(foot) and foot[j]==bytes.fromhex('12000000'):
        start,skip,cmd=foot[j:j+3]
        require(len(skip)>=4 and skip[:3]==bytes.fromhex('700000') and len(skip)==4+skip[3] and all(x==0 for x in skip[4:]),'bad BSRAM address record')
        require(len(cmd)==4 and cmd[:2]==bytes.fromhex('4e80'),'bad BSRAM count')
        cols=int.from_bytes(cmd[2:],'little');require(0<cols<=56,'invalid BSRAM sequence length')
        n=cols*256
        data=foot[j+3:j+3+n];require(len(data)==n,'truncated BSRAM sequence')
        prefix=check_frames(data,prefix+start+skip+cmd,26)
        check_end(foot[j+3+n],prefix)
        blocks.append({'sequence_columns':cols,'frames_crc_passed':n,'skip_record_count':skip[3]})
        j+=4+n;prefix=b''
    require(foot[j:]==[bytes.fromhex('6800000000000000'),bytes.fromhex('0a000000'+usercode),b'\xff'*8,bytes.fromhex('08000000'),b'\xff'*16,b'\xff'*2],'unknown trailing record')
    return {'main_frames_crc_passed':count,'main_frame_bytes':67,
            'main_terminator_crc_passed':True,'slot_records':3,'slot_crc_passed':2,
            'slot_first_crc_not_validated':True,'bsram_blocks':blocks,
            'bsram_frames_crc_passed':sum(b['frames_crc_passed'] for b in blocks),
            'bsram_terminator_crc_passed':len(blocks),'final_sequence_matches_known_format':True,
            'header_and_slots_sha256':sha(b''.join(hdr+foot[:9])),
            'usercode':usercode},grid,hdr,foot[:9],foot[j:]

def loader_checksum(grid):
    payload=b''.join(r[:-8] for r in grid)
    require(len(payload)%2==0,'unaligned checksum data')
    return sum(int.from_bytes(payload[i:i+2],'big') for i in range(0,len(payload),2))&0xffff

def audit(stock,candidate,binpath):
    sraw=read_exact(stock,'stock')
    craw=candidate.read_bytes(); br=binpath.read_bytes()
    require((len(craw),sha(craw))==(7143922,'2277588d903c7510e860a75f187f9e706ec709e87dca8390999cd43e2d4c17ab'),'R76 FS hash mismatch')
    require((len(br),sha(br))==(888722,'caf1e90f044f192e61ce383496fd4fc5f796d9495e0d8a86af58583ae360b633'),'R76 BIN hash mismatch')
    si,sbits=inspect(sraw); ci,cbits=inspect(craw)
    require(cbits==br,'candidate binary does not match packed FS')
    sr,sg,sh,ss,sf=check_image(rows(sraw),'1337d00d'); cr,cg,ch,cs,cf=check_image(rows(craw),'50585276')
    require(sh==ch,'header differs from stock')
    require(ss==cs,'pre-BSRAM slot block differs from stock')
    require(sf[:1]+sf[2:]==cf[:1]+cf[2:],'unexpected final command differences')
    require(si['security_header_present'] and ci['security_header_present'],'security mismatch')
    # Reproduce algorithm of pinned loader's fsparser.cpp (uncompressed,
    # CRC enabled, zero address padding for GW5A). Compare, do not alter.
    stock_sum=loader_checksum(sg); candidate_sum=loader_checksum(cg)
    result={'checkpoint':'CHR-R79','stock':sr,'candidate':cr,'comparison':{
        'exact_size_hash_match':True,'file_bin_equivalence':True,'all_header_records_identical':True,
        'all_pre_bsram_slot_records_identical':True,'final_sequence_only_usercode_differs':True,
        'main_frames_identical':sum(a==b for a,b in zip(sg,cg)),
        'main_frames_different':sum(a!=b for a,b in zip(sg,cg)),
        'main_bsram_frame_crcs_total':sr['main_frames_crc_passed']+cr['main_frames_crc_passed']+sr['bsram_frames_crc_passed']+cr['bsram_frames_crc_passed']},
        'pinned_openfpgaloader_1_2_0_calculated_finalization_word':{'stock':f'{stock_sum:08x}','candidate':f'{candidate_sum:08x}'},
        'actual_file_embedded_usercode':{'stock':sr['usercode'],'candidate':cr['usercode']},
        'vendor_comment_checksum':{'stock':re.search(rb'//CheckSum: 0x([0-9A-Fa-f]+)',sraw)[1].decode().lower(),'candidate':re.search(rb'//CheckSum: 0x([0-9A-Fa-f]+)',craw)[1].decode().lower()},
        'limitation':'First auxiliary slot CRC seed not independently recovered; exact stock equality. Calculated loader word is source-level reproduction, not hardware readback; actual impact not demonstrated.',
        'device_calls':0,'hardware_authorized':False}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stock',type=Path);p.add_argument('candidate',type=Path);p.add_argument('candidate_bin',type=Path);a=p.parse_args()
    print(json.dumps(audit(a.stock,a.candidate,a.candidate_bin),indent=2))
