from cpu_provider import CpuSectorProvider,digest
from pathlib import Path
import sys,json
def pattern(lba):
 return bytes((i*37+(lba>>((i%4)*8)))&255 for i in range(512))
def main():
 archive,lib,root=map(Path,sys.argv[1:4])
 argv=sys.argv
 p=CpuSectorProvider(archive,lib,root,pattern)
 assert sys.argv is argv
 for lba in (0,17,0x12ffffff,0xfffffffe):
  assert p.read_sector(lba)==pattern(lba)
 for f in ('cmd_tx_timeout','cmd_rx_timeout','token_timeout','bad_status'):
  assert p.read_sector(17,f) is None
 assert p.read_sector(17,'corrupt_payload')!=pattern(17)
 assert p.read_sector(17)==pattern(17)
 print(json.dumps(dict(archive_sha256=digest(archive.read_bytes()),sameboy_sha256=digest(lib.read_bytes()),
                   tests=len(p.records),effective_cart_writes=0,physical_hardware=False,trials=p.records),indent=2))
if __name__=='__main__':main()
