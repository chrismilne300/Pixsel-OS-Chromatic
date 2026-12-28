"""Compare owner and supplied vendor ZIP GBOS layout without emitting binary."""
import sys, pathlib, json, zipfile, hashlib
p=pathlib.Path
a=p(sys.argv[1]).read_bytes(); b=zipfile.ZipFile(sys.argv[2]).read('EDGB/GBOS.GB')
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(a)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
assert sha(b)=='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
def decode(x):
 assert x[0x029f]==0x21 and x[0x02a2]==0x11 and x[0x0297]==x[0x02c7]==0xc3
 u=lambda i:int.from_bytes(x[i:i+2],'little')
 return dict(overlay_dest=hex(u(0x02a0)),overlay_source=hex(u(0x02a3)),cold_entry=hex(u(0x0298)),overlay_entry=hex(u(0x02c8)),compatibility_stub_target=hex(u(0x4b35)) if x[0x4b34]==0xc3 else None)
assert decode(a)==dict(overlay_dest='0x800',overlay_source='0xa800',cold_entry='0x4b34',overlay_entry='0x4b34',compatibility_stub_target=None)
assert decode(b)==dict(overlay_dest='0x216',overlay_source='0xa216',cold_entry='0x8e5',overlay_entry='0x8e5',compatibility_stub_target='0x8e5')
zones=[]
for start,end in [(0,0x800),(0x800,0x8000),(0x216,0x800),(0x200,0x268)]:
  x,y=a[start:end],b[start:end];zones.append(dict(start=hex(start),end_exclusive=hex(end),different_bytes=sum(i!=j for i,j in zip(x,y)),owner_sha256=sha(x),vendor_sha256=sha(y)))
print(json.dumps(dict(owner_sha256=sha(a),vendor_sha256=sha(b),owner=decode(a),vendor=decode(b),zones=zones,physical_access=False),indent=2))
