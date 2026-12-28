"""R26 composed actual CPU sector reads -> paired independent synthetic reference gate
-> unchanged R17 FAT catalogue (host C). No device or ROM output.
Usage: python run_integration.py OWNER.zip libsameboy.so CPU_DIR CAT_DIR GATE_DIR
"""
import sys,hashlib,json,struct
from pathlib import Path
from collections import Counter
from types import MappingProxyType
archive,lib,cpu_dir,cat_dir,gate_dir=map(Path,sys.argv[1:])
sys.path[:0]=[str(cpu_dir),str(cat_dir),str(gate_dir)]
from cpu_provider import CpuSectorProvider
from provider import Catalogue
from fixture import make_fixture
from gate import VerifiedProvider
def digest(b):return hashlib.sha256(b).hexdigest()
def names(page):return [e['name'] for e in page['entries']]
def expected(page,n,more=False):
 assert page['status']==0 and page['valid'] and names(page)==n and bool(page['more'])==more,page
def invalid(page):
 assert page['status']!=0 and not page['valid'] and not page['entries'] and page['total']==0 and page['raw_zeroed'],page
def variant(sectors,meta):
 # Replace only directory-entry name and size, not the FAT parser, UI, or payload.
 m=dict(sectors);lba=meta['fault_lba'];b=bytearray(m[lba])
 assert b[64:75]==b'COLOUR  GBC'
 b[64:75]=b'MILO    GBC';struct.pack_into('<I',b,64+28,262144)
 assert b[96:107]==b'ITEM0001GB '
 b[96:107]=b'POCKET  GB '
 assert b[416:427]==b'ITEM0011GB '
 b[416:427]=b'PIXSEL  GB '
 m[lba]=bytes(b)
 return m
cat=Catalogue(cat_dir/'libcatalogue.so')
logs={}
class Session:
 def __init__(self,case,*,modified=False,fault=None,fault_after=1,limit=1024):
  self.cap,sectors,self.meta=make_fixture(case)
  if modified:sectors=variant(sectors,self.meta)
  # Independent immutable fixture copy; physical reference not implied.
  self.reference=MappingProxyType(dict(sectors))
  self.wire=dict(sectors);self.cpu=CpuSectorProvider(archive,lib,cpu_dir/'prior',self.wire.__getitem__)
  self.inject=fault;self.fault_after=fault_after;self.target_hits=0
  def transport(lba):
   if lba==self.meta['fault_lba']:
    self.target_hits+=1
    if self.inject is not None and self.target_hits==self.fault_after:
     return self.cpu.read_sector(lba,fault=self.inject)
   return self.cpu.read_sector(lba)
  self.gate=VerifiedProvider(transport,dict(self.reference),self.cap,max_reads=limit)
  self.pages=[]
 def page(self,path,p=0):
  result=cat.page(path,p,self.gate,self.cap,epoch=1)
  self.pages.append(dict(path=path,page=p,result=result))
  return result
 def finish(self,label):
  # Preserve exact full raw and gate receipts in separate JSON for reproducibility.
  raw=self.cpu.records
  logs[label]=dict(capacity=self.cap,fixture_sha256=self.gate.reference_sha256,
      cpu_calls=len(raw),target_hits=self.target_hits,gate_clean=self.gate.clean,
      gate_fault=str(self.gate.fault),pages=self.pages,cpu_records=raw,gate_records=self.gate.records)
  print(label,len(raw),[(x['path'],x['page'],x['result']['status']) for x in self.pages],file=sys.stderr,flush=True)

# Original R17 expected listings, including nested and paginated entries.
s=Session(0)
expected(s.page(''),['PXR15A.GB','OTHER.GBC','GB','GBC'])
expected(s.page('GB'),['NESTED','DEMO.GB','LONGNA~1.GBC'])
expected(s.page('GB/NESTED'),['TEST2.GB'])
p0=s.page('GBC');expected(p0,['COLOUR.GBC']+[f'ITEM{i:04d}.GB' for i in range(1,6)],True)
p1=s.page('GBC',1);expected(p1,[f'ITEM{i:04d}.GB' for i in range(6,12)])
assert p0['total']==p1['total']==12 and p0['fingerprint']==p1['fingerprint']
invalid(s.page('GBC',2));assert s.gate.clean
s.finish('superfloppy')
s=Session(1);expected(s.page(''),['PXR15A.GB','OTHER.GBC','GB','GBC']);s.finish('mbr')
s=Session(0,modified=True)
p0=s.page('GBC');expected(p0,['MILO.GBC','POCKET.GB']+[f'ITEM{i:04d}.GB' for i in range(2,6)],True)
assert p0['entries'][0]['bytes']==262144
p1=s.page('GBC',1);expected(p1,[f'ITEM{i:04d}.GB' for i in range(6,11)]+['PIXSEL.GB'])
s.finish('dynamic_names')
# Late faults after some valid reads and a previously displayed page.
for fault in ('cmd_tx_timeout','cmd_rx_timeout','token_timeout','corrupt_payload'):
 s=Session(0,fault=fault,fault_after=10)
 expected(s.page(''),['PXR15A.GB','OTHER.GBC','GB','GBC'])
 invalid(s.page('GBC'));assert not s.gate.clean
 n=len(s.cpu.records);invalid(s.page(''));assert len(s.cpu.records)==n
 s.finish(fault)
s=Session(0);expected(s.page('GBC'),['COLOUR.GBC']+[f'ITEM{i:04d}.GB' for i in range(1,6)],True);s.finish('new_session')
print(json.dumps(dict(scenarios=logs,physical_access=False,physical_writes=0,native_parser_cpu=False,fixture_metadata_only=True),indent=2))
