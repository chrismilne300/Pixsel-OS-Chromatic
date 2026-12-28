"""Independent validation of actual SameBoy direct-fixture C receipt, not a hardware result."""
import json,sys
from pathlib import Path
d=json.JSONDecoder().raw_decode(Path(sys.argv[1]).read_text())[0]
def u16(b,i):return int.from_bytes(b[i:i+2],'little')
def u32(b,i):return int.from_bytes(b[i:i+4],'little')
summary=[]
for r in d["results"]:
 h=bytes.fromhex(r["receipt"]); assert h[:4]==b'R27N' and h[4:6]==bytes([1,23])
 assert (u16(h,6),u16(h,8),u16(h,10),u16(h,12),h[14],h[15])==(0,26,1024,512,119,128)
 raw=bytes.fromhex(r["records"]); assert len(raw)==23*128 and r['effective_writes']==0
 pages=[]
 for i in range(h[5]):
  rec=raw[i*128:(i+1)*128];p=rec[9:]
  es=[]
  for j in range(6):
   e=p[18*j:18*j+18]
   if e[13]:es.append(dict(name=e[:13].split(b'\0')[0].decode(),kind=e[13],bytes=u32(e,14)))
  pages.append(dict(index=i,status=rec[0],case=rec[1],mode=rec[2],page=rec[3],sticky=rec[4],raw=u16(rec,5),pairs=u16(rec,7),entries=es,total=u16(p,112),epoch=u16(p,114),count=p[116],valid=p[117],more=p[118],fingerprint=u32(p,108),page_zeroed=not any(p)))
 def names(i):return [x['name'] for x in pages[i]['entries']]
 assert names(0)==['PXR15A.GB','OTHER.GBC','GB','GBC']
 assert names(1)==['NESTED','DEMO.GB','LONGNA~1.GBC'] and names(2)==['TEST2.GB']
 assert names(3)==['COLOUR.GBC']+[f'ITEM{j:04d}.GB' for j in range(1,6)]
 assert names(4)==[f'ITEM{j:04d}.GB' for j in range(6,12)]
 assert pages[3]['more']==1 and pages[4]['more']==0 and pages[3]['fingerprint']==pages[4]['fingerprint']
 assert pages[5]['page_zeroed'] and pages[5]['status']==5
 assert names(6)==names(0) and names(7)[0:2]==['MILO.GBC','POCKET.GB'] and pages[7]['entries'][0]['bytes']==262144
 assert names(8)[-1]=='PIXSEL.GB'
 for j in (9,12,15,18):
  assert pages[j]['valid'] and pages[j+1]['status']==3 and pages[j+1]['sticky'] and pages[j+1]['page_zeroed']
  assert pages[j+2]['status']==1 and pages[j+2]['sticky'] and pages[j+2]['page_zeroed'] and pages[j+2]['raw']==pages[j+1]['raw']
 assert pages[21]['valid'] and names(21)==names(3)
 assert pages[22]['status']==3 and pages[22]['sticky'] and pages[22]['page_zeroed'] and pages[22]['raw']==1024 and pages[22]['pairs']==512
 summary.append(dict(model=r['model'],steps_upper_bound=r['steps_upper_bound'],min_sampled_sp=r['min_sampled_sp'],assertions=26,pages=pages,physical_access=False))
print(json.dumps(dict(image_sha256=d['image_sha256'],results=summary),indent=2))
