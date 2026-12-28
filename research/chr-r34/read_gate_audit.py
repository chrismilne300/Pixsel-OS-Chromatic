"""Local metadata-only audit. No hardware access or emitted ROM."""
from pathlib import Path
from hashlib import sha256
from zlib import crc32
import json,sys
cap='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
def read(p):
 p=Path(p);assert p.is_file();return p.read_bytes()
def digest(b):return sha256(b).hexdigest()
b=read(sys.argv[1]);assert digest(b)==cap
def adr(p):return int.from_bytes(b[p:p+2],'little')
e=0x5d1
assert crc32(b[e:e+256])==0x597d9828
assert (b[e],b[e+1],b[e+2],adr(e+3),b[e+5],b[e+6],b[e+7],b[e+8],adr(e+9),b[e+13],adr(e+14))==(0x3e,7,0xea,0xbf00,0x79,0xf6,8,0xea,0xbf80,0xc3,0x100)
assert (b[0x3e6],adr(0x3e7),b[0x3e9],b[0x3ea],b[0x3eb],adr(0x3ec),b[0x3ee],adr(0x3ef),b[0x3f1],adr(0x3f2))==(0xea,0x213,0x3e,2,0xea,0xbf00,0xfa,0x213,0xea,0xbf80)
assert (b[0x3b1],adr(0x3b2),b[0x3f5],adr(0x3f6),b[0x3f8],b[0x3f9])==(0xea,0xbe00,0xfa,0xbf00,0xe6,0x40)
def summarize(p,pin):
 data=read(p);assert digest(data)==pin
 d=json.JSONDecoder().raw_decode(data.decode())[0];assert d['rom_sha256']==cap and not d['physical_access']
 r=[x for x in d['results'] if x['fault'] is None]
 assert len(r)==6 and {x['model'] for x in r}=={2,517}
 w={'0213':3,'bf00':5,'bf80':5,'be00':9}
 for x in r:
  assert x['copy_writes']==512 and x['effective_cart_writes']==0 and x['status']==0 and x['blocked_by_address']==w
  assert len(x['commands'])==1 and x['commands'][0]['command']==0x52
 return dict(source_digest=pin,successful_reads=len(r),cart_stores_per_success=w,cart_stores_total_per_success=sum(w.values()),external_ram_window_stores_per_success=19,effective_writes=0,status_and_data_modeled=True)
print(json.dumps(dict(capture_digest=cap,handoff=dict(source='05D1',wram_crc32='597D9828',selector=7,config_expression='C OR 08h',entry='0100'),stock_helper=dict(entry='03E6',selector=2,logical_config_shadow='0213',selector_address='BF00',config_address='BF80',data_address='BE00',ready_mask=0x40),game_mode_selector_differs=True,raw=summarize(sys.argv[2],'c5dd88cf3362673c5f51489c479d549140f3abf1eff933e091916d53614a018b'),adapted=summarize(sys.argv[3],'ffff6e7ae09ccc94d7ed0c7f8a2a9851ff608e6a0c19dee98d0e8adab86b3ea0'),physical_decode_proven=False,no_bus_write_listing_proven=False,physical_access=False,rom_emitted=False),indent=2))
