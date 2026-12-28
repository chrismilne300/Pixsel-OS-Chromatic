"""Independent host audit of R27 native WRAM receipt against R26 host oracle.
Usage: python verify_native.py native-receipt.bin r26_summary.json
The supplied bytes must be the readback of D000 onward from SameBoy.
No physical device access.
"""
import sys,struct,json,hashlib
from pathlib import Path
from collections import Counter
def u16(b,n):return struct.unpack_from("<H",b,n)[0]
def u32(b,n):return struct.unpack_from("<I",b,n)[0]
def audit(raw,oracle):
 assert raw[:4]==b"R27N" and raw[4]==1
 n=raw[5];assert u16(raw,6)==0 and u16(raw,8)>0
 assert raw[14:16]==bytes([119,128]) and len(raw)==32+n*128
 expected=[]
 for name in ("superfloppy","mbr","dynamic_names","cmd_tx_timeout","cmd_rx_timeout","token_timeout","corrupt_payload","new_session"):
  for p in oracle["scenarios"][name]["pages"]:expected.append((name,p))
 assert n in (len(expected),len(expected)+1),(n,len(expected))
 out=[]
 for i in range(n):
  x=raw[32+i*128:32+(i+1)*128]
  status,fixture,fault,page,sticky=x[:5];reads=u16(x,5);accepted=u16(x,7)
  result=x[9:];assert len(result)==119
  fingerprint=u32(result,108);total=u16(result,112);epoch=u16(result,114)
  count,valid,more=result[116:119]
  assert count<=6 and valid<=1 and more<=1 and reads<=1024 and accepted*2<=reads
  entries=[]
  for k in range(count):
   a=result[k*18:(k+1)*18];name=a[:13].split(b"\0",1)[0].decode("ascii")
   entries.append({"name":name,"kind":a[13],"bytes":u32(a,14)})
  if i<len(expected):
   label,p=expected[i];r=p["result"]
   # Reuse independent R26 output oracle rather than hardcoded game list.
   assert page==p["page"],(i,page,p)
   assert bool(valid)==bool(r["valid"]) and bool(more)==bool(r["more"]),(i,valid,more,r)
   assert entries==r["entries"],(i,entries,r["entries"])
   assert total==r["total"] and fingerprint==r["fingerprint"],(i,total,fingerprint,r)
   if r["valid"]:assert status==0 and epoch!=0 and not sticky
   else:assert status!=0 and not any(result),(i,status,result.hex())
   if label.endswith("timeout") or label=="corrupt_payload":
    index=i-9
    if index%3==0:assert not sticky
    elif index%3==1:assert sticky
    else:assert sticky and reads==out[-1]["raw_reads"],(i,reads,out[-1])
  else:
   label="bounded_cycle";assert status!=0 and not any(result) and sticky
  out.append(dict(index=i,scenario=label,status=status,fixture=fixture,fault=fault,page=page,sticky=bool(sticky),raw_reads=reads,accepted_pairs=accepted,entries=entries,total=total,fingerprint=fingerprint,epoch=epoch,valid=bool(valid),more=bool(more)))
 return dict(record_count=n,checks=u16(raw,8),max_raw=u16(raw,10),max_accepted=u16(raw,12),receipt_sha256=hashlib.sha256(raw).hexdigest(),cases=out)
if __name__=="__main__":
 raw=Path(sys.argv[1]).read_bytes();oracle=json.loads(Path(sys.argv[2]).read_text())
 result=audit(raw,oracle)
 # A single changed filename, missing validity, stale output, and altered count must fail.
 for offset in (32+9,32+9+117,32+5*128+9,5):
  bad=bytearray(raw);bad[offset]^=1
  try:audit(bad,oracle)
  except (AssertionError,UnicodeError):pass
  else:raise AssertionError(("mutation accepted",offset))
 result["negative_mutations_rejected"]=4
 print(json.dumps(result,indent=2))
