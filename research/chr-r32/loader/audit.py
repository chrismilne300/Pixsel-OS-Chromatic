"""Offline semantic anchors only; never emits vendor firmware or physical commands."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json
import sys

def digest(x): return sha256(x).hexdigest()
def offsets(img, q):
    return [f'{i:04X}' for i in range(len(img)-len(q)+1) if img[i:i+len(q)] == q]
def u16(x, i): return int.from_bytes(x[i:i+2], 'little')
def check_bytes(x, addr, s):
    assert x[addr:addr+len(bytes.fromhex(s))] == bytes.fromhex(s)
def spans(x):
    dest=u16(x,0x2a0)
    source=u16(x,0x2a3)
    first=x[0x2a6];last=x[0x2bc];second_source=u16(x,0x2b8)
    assert first==8 and last==16
    result=[]
    for bank in range(first,last):
        src=source if bank==first else second_source
        count=0xb000-src
        result.append((bank, dest, count))
        dest+=count
    assert dest==0x8000
    return result
z=Path(sys.argv[1]).read_bytes(); c=Path(sys.argv[2]).read_bytes()
assert digest(z)=='c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455'
assert digest(c)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
with ZipFile(sys.argv[1]) as f: a=f.read('EDGB/GBOS.GB')
assert digest(a)=='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
for x in (c,a):
    # Verify power-up marker, full initial ROM mirror, and activation write marker.
    check_bytes(x,0x028f,'fa0002fea5c4ca02')
    check_bytes(x,0x02ca,'3e04ea00bf3e02ea80bf0618210000')
    check_bytes(x,0x02f3,'3e04ea00bf3e03ea80bf3ea5ea000279ea1202c9')
    check_bytes(x,0x02bf,'3e01ea010231f0dfc3')
    check_bytes(x,0x059c,'3e04ea00bf3e03ea80bfc9')
    check_bytes(x,0x029a,'3e05ea00bf')
    check_bytes(x,0x02ac,'1a221c20fb')
    assert x[0x0200:0x0202]==b'\x00\x00'
check_bytes(c,0x0246,'c3e105')
check_bytes(c,0x05e1,'cd9c05c3ea05')
check_bytes(c,0x4bdf,'2101027eb7202c')
check_bytes(c,0x4c5e,'e806')
check_bytes(c,0x4c83,'c5cd4602')
check_bytes(c,0x4cab,'cd6702')
assert c[0x0515:0x56b]==a[0x0515:0x56b]

def summarize(x):
   blocks=spans(x)
   return {
    'sha256':digest(x),
    'activation_destination_first':f'{blocks[0][1]:04X}',
    'activation_destination_last':'7FFF',
    'activation_payload_bytes':sum(n for _,_,n in blocks),
    'activation_bank_size_schedule':[n for _,_,n in blocks],
    'activation_continuation':f'{u16(x,0x2c8):04X}',
    'marker_A5_store_locations':offsets(x, bytes.fromhex('ea0002')),
    'activation_marker_store_locations':offsets(x,bytes.fromhex('ea0102')),
    'mode3_select_sequence_locations':offsets(x,bytes.fromhex('3e04ea00bf3e03ea80bf')),
    'legacy_write_path_select_sequence_locations':offsets(x,bytes.fromhex('3e04ea00bf3e04ea80bf')),
    'activation_has_explicit_NOR_unlock_signature':x[0x029a:0x02ca].find(bytes.fromhex('eaaaaa'))>=0 or x[0x029a:0x02ca].find(bytes.fromhex('eaaa0a'))>=0,
    'mirror_bytes':32768,
    'cold_boot_marker_initial_value':x[0x200],
    'overlay_marker_initial_value':x[0x201],
   }
out={'archive':summarize(a),'capture':summarize(c),'physical_decode_proven':False,'physical_writes':False,'scope':'Static logical bytes; single capture failed integrity; no exact hardware register behavior proven'}
assert out['capture']['activation_marker_store_locations']==['02C1']
assert out['capture']['legacy_write_path_select_sequence_locations']==[]
assert out['archive']['legacy_write_path_select_sequence_locations']==['073A']
print(json.dumps(out,indent=2))
