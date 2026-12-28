"""Static overlay schedule check; only reads owner archive/capture."""
import argparse,hashlib,json,pathlib,zipfile
H=lambda v:hashlib.sha256(v).hexdigest()
p=argparse.ArgumentParser();p.add_argument("archive",type=pathlib.Path);p.add_argument("capture",type=pathlib.Path);x=p.parse_args()
assert H(x.archive.read_bytes())=="c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455"
b=x.capture.read_bytes();assert H(b)=="2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd"
with zipfile.ZipFile(x.archive) as z:
 r=z.read("EDGB/GBOS.GB");assert "Extract the EDGB folder" in z.read("EDGB/READ AND THEN DELETE.txt").decode()
assert H(r)=="a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae"
for lo,hi,expected in [(0x29a,0x2ca,"d9786e9003599fb52cee0819680947a89093a813a2ab20133a2b414604489679"),(0x4b78,0x4c21,"477aabdda3e376e244d9a77aeefeecaa0fa3501dfe97260a3e7f12d86d9fed54"),(0x4c4c,0x4cb3,"3c7cee1a03849ce6d366fc8c809db09fc77aafe34b78d0caa1527d5802a37c3f")]:assert H(b[lo:hi])==expected
for img,o,f in [(b,0x4c3a,0x4cb3),(r,0x49ee,0x4a67)]:
 assert img[o:o+14]==b"OS loading...\0" and img[f:f+16]==b"/EDGB/GBOS    GB"
def u16(x,i):return int.from_bytes(x[i:i+2],"little")
def sim(x):
 dest=u16(x,0x2a0);firstsrc=u16(x,0x2a3);firstbank=x[0x2a6];endbank=x[0x2bc]
 assert firstbank==8 and endbank==16
 lo=dest;spans=[]
 for bank in range(firstbank,endbank):
  start=firstsrc if bank==firstbank else u16(x,0x2b8)
  n=0xb000-start;spans.append(n);dest+=n
 assert dest==0x8000
 return {"destination_first":f"{lo:04X}","destination_last":f"{dest-1:04X}","copied":dest-lo,"activation_range_overlap":max(0,min(dest,0x2ca)-max(lo,0x29a)),"bank_counts":spans,"post_copy_jump":f"{u16(x,0x2c8):04X}"}
out={"scope":"static logical schedule only, not device access or memory type proof","capture":sim(b),"archive":sim(r),
 "old_marker_clear_padding":all(v==0xff for v in b[0x26a:0x280]+b[0x767:0x800]),"erase_shaped_region_same":b[0x515:0x56b]==r[0x515:0x56b]}
assert out["capture"]["copied"]==30720 and out["capture"]["activation_range_overlap"]==0 and out["archive"]["copied"]==32234
assert out["old_marker_clear_padding"] and out["erase_shaped_region_same"]
print(json.dumps(out,indent=2))
