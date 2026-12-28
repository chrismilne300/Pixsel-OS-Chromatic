"""Verify explicit old SDCC ABI through exact R25 driver overlay before integration."""
import sys,json
from overlay import run_native
rom,archive,lib,prior=sys.argv[1:]
res=run_native(rom,archive,lib,prior,lambda *_:bytes(range(256))*2,
 fault_plan=lambda case,mode,lba,n:{1:'cmd_tx_timeout',2:'cmd_rx_timeout',3:'token_timeout',4:'corrupt_payload'}.get(mode),
 extra_receipt=lambda g,r:[r(g,0xd000+i) for i in range(16)])
assert res['receipt'][4:11]==[0,0,0xd2,0xd2,0xd3,0,1],res['receipt']
print(json.dumps(res,indent=2))
