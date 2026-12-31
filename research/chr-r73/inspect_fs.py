#!/usr/bin/env python3
"""Offline exact-file/FS stream inspector. No I/O except reading local files.
Does not generate firmware, launch a programmer, change a bit, or certify hardware.
Header semantics from pinned openFPGALoader v1.2.0 fsparser.cpp.
"""
import argparse, hashlib, json, re
from pathlib import Path

EXPECTED = {
    'stock': (7465794,'3e37ee1f3b3aa8bce2075f6e8217053023114ce21c46492c65269577f0277fde'),
    'candidate': (7197666,'3a31f6e562dea4606ee93244598d423312fb2f3d27c74d56b4790ab8334056aa'),
    'candidate_bin': (895376,'ccd356c21a2eeb8be4c8cdf86ff01dc197a1a0a17641cd5916bc4aded63ac6ed')
}
def require(c, msg):
    if not c: raise ValueError(msg)
def read_exact(path, kind):
    raw=path.read_bytes()
    require((len(raw),hashlib.sha256(raw).hexdigest())==EXPECTED[kind],f'{kind} size/hash mismatch')
    return raw
def sha(data): return hashlib.sha256(data).hexdigest()
def inspect(raw):
    lines=raw.splitlines()
    bits=bytearray()
    header={}
    data_lines=0
    in_header=True
    ended=False
    for n, line in enumerate(lines,1):
        if not line:
            ended=True
            continue
        require(not ended, f'nonempty line after blank at {n}')
        if line.startswith(b'/'): continue
        require(len(line)%8==0 and re.fullmatch(rb'[01]+',line),f'invalid bit line {n}')
        data=bytes(int(line[i:i+8],2) for i in range(0,len(line),8))
        bits.extend(data)
        if not in_header:
            data_lines+=1
            continue
        key=data[0]&0x7f
        if key not in (0x06,0x0a,0x0b,0x10,0x12,0x51,0x52,0x3b): continue
        require(key not in header, f'duplicate header key {key:02x}')
        if key in (0x06,0x10,0x51,0x52): require(len(data)==8,f'wrong header length {key:02x}')
        if key in (0x0b,0x12,0x3b): require(len(data)==4,f'wrong header length {key:02x}')
        header[key]=int.from_bytes(data,'big')
        if key==0x3b: in_header=False
    require(not in_header and data_lines>0 and 0x06 in header and 0x10 in header,'missing expected header/config data')
    idcode=header[0x06]&0xffffffff
    require(idcode&0x0fffffff==0x0001281b,'wrong target ID')
    require(bool((header[0x3b]>>23)&1),'CRC disabled')
    require(not bool((header[0x10]>>12)&1),'program-done bypass enabled')
    info={'fs_size':len(raw),'fs_sha256':sha(raw),'target_idcode':f'{idcode:08x}',
          'crc_header_enabled':True,'security_header_present':0x0b in header,
          'compressed_header':bool((header[0x10]>>13)&1),
          'done_bypass':False,'declared_config_data_lines':header[0x3b]&0xffff,
          'observed_post_header_lines':data_lines,'packed_msb_size':len(bits),
          'packed_msb_sha256':sha(bits)}
    if 0x52 in header:info['header_spi_address']=f'{header[0x52]&0xffffffff:08x}'
    return info, bytes(bits)

def verify(stock,candidate,candidate_bin):
    si,sbits=inspect(read_exact(stock,'stock'))
    ci,cbits=inspect(read_exact(candidate,'candidate'))
    binraw=read_exact(candidate_bin,'candidate_bin')
    require(ci['security_header_present'],'unexpected candidate security configuration; inspect manually')
    require(not ci['compressed_header'],'unexpected candidate compression; inspect manually')
    reverse=bytes(int(f'{i:08b}'[::-1],2) for i in range(256))
    return {'checkpoint':'CHR-R73','stock':si,'candidate':ci,
            'candidate_bin':{'size':len(binraw),'sha256':sha(binraw),'equals_packed_msb_fs':binraw==cbits,
                             'equals_bit_reversed_fs':binraw==cbits.translate(reverse)},
            'flash_reference':'packed MSB stream reflects audited loader external-flash parser, not proof of installed bytes; no actual dump supplied',
            'candidate_matches_stock':cbits==sbits,'hardware_authorized':False,'device_calls':0}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stock_fs',type=Path)
    p.add_argument('candidate_fs',type=Path)
    p.add_argument('candidate_bin',type=Path)
    a=p.parse_args()
    try: print(json.dumps(verify(a.stock_fs,a.candidate_fs,a.candidate_bin),indent=2))
    except (OSError,ValueError) as exc: p.exit(2,f'REVIEW_REQUIRED: {exc}\n')
if __name__=='__main__': main()
