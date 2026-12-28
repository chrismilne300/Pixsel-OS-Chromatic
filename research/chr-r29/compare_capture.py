#!/usr/bin/env python3
"""Offline compare a user-supplied 32 KiB image to the owner archive.
Never communicates with a device or exports executable bytes."""
import argparse,hashlib,json,pathlib,zipfile,zlib
def sha(b):return hashlib.sha256(b).hexdigest()
def crc(b):return f'{zlib.crc32(b):08X}'
def read_regular(path):
 p=pathlib.Path(path)
 if not p.is_file() or p.is_symlink():raise ValueError('Expected existing regular file')
 return p.read_bytes()
def compare(capture,archive):
 b=read_regular(capture);zbytes=read_regular(archive)
 if len(b)!=32768 or sha(zbytes)!='c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455':raise ValueError('Size or archive pin mismatch')
 with zipfile.ZipFile(archive) as z:a=z.read('EDGB/GBOS.GB')
 if len(a)!=32768 or sha(a)!='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae':raise ValueError('Reference pin mismatch')
 old=a[0x5c6:0x6c6];new=b[0x5d1:0x6d1]
 matches=[]
 for address in (0x3f5,0xb0f,0xa24,0xe5f,0xfdd):
  for count in (48,32,24,16,12,8):
   n=a[address:address+count]
   locs=[i for i in range(len(b)-count+1) if b[i:i+count]==n]
   if locs:break
  else:count=0;locs=[]
  matches.append({'ref_address':f'{address:04X}','exact_prefix_length':count,'candidate_addresses':[f'{i:04X}' for i in locs]})
 return {'capture_sha256':sha(b),'archive_sha256':sha(zbytes),'reference_sha256':sha(a),'size':len(b),'header_equal':b[0x100:0x150]==a[0x100:0x150],'same_offset_mismatch_count':sum(x!=y for x,y in zip(a,b)),'boot_residue':{'old_offset':'05C6','new_offset':'05D1','length':256,'old_crc32':crc(old),'new_crc32':crc(new),'old_first16':crc(old[:16]),'new_first16':crc(new[:16]),'difference_offsets':[f'{i:02X}' for i,(x,y) in enumerate(zip(old,new)) if x!=y]},'prefix_anchors_not_execution_proof':matches,'physical_access':False}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture');p.add_argument('archive');args=p.parse_args();print(json.dumps(compare(args.capture,args.archive),indent=2))
