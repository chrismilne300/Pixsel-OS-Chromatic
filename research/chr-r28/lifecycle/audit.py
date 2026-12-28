"""Independent receipt cross-check; no hardware."""
import json,sys,hashlib
from pathlib import Path
from collections import Counter
raw=Path(sys.argv[1]).read_text();d=json.JSONDecoder().raw_decode(raw)[0]
names=["healthy-contiguous-repeat-jump-close","stop-tx-timeout","stop-rx-timeout","stop-nonzero-status",
       "post-stop-ready-timeout","initial-token-timeout","restart-rx-timeout","sequential-token-timeout",
       "close-ready-timeout","inactive-close","sentinel-LBA-preflight","upper-valid-LBA-close"]
models=[2,517];n=len(names)
assert len(d["results"])==2*n and not d["physical_access"] and d["additional_candidate_bytes"]==36
summary=[];totals=Counter()
for i,name in enumerate(names):
 a,b=d["results"][i],d["results"][i+n]
 assert [a["model"],b["model"]]==models and a["mode"]==b["mode"]==i
 assert {k:v for k,v in a.items() if k!="model"}=={k:v for k,v in b.items() if k!="model"}
 r=a["records"];wr=bytes.fromhex(a["receipt"])
 assert wr[:4]==b"R28L" and wr[4]==wr[15]==i and wr[12]==len(r) and wr[14]==1
 assert wr[4+wr[13]]==0xe1 # terminal read rejected by native gate
 assert not a["effective_cart_writes"]
 for t in r:
  assert t["stack_balanced"]
  assert t["copy_writes"] in (0,512)
  if t["copy_writes"]:
   assert t["source_lba"]==t["lba"] and t["data_reads"]==515 and t["e"]==0
   want=bytes((j*3+t["source_lba"])&255 for j in range(512))
   assert t["payload_sha256"]==hashlib.sha256(want).hexdigest()
 cmds=[j for t in r for j in t["commands"]]
 totals.update(raw_calls=2*len(r),command_count=2*len(cmds),copy_count=2*sum(t["copy_writes"]==512 for t in r),
               blocked_writes=2*a["blocked_attempts"],steps=2*a["steps"],
               CMD12=2*sum(j["command"]==0x4c for j in cmds),CMD18=2*sum(j["command"]==0x52 for j in cmds))
 summary.append(dict(name=name,backend_final=a["final_fixture_state"],raw_calls=len(r),outputs=[t["e"] for t in r],
   command_sequences=[[f"{j['command']&63:02d}" for j in t["commands"]] for t in r],
   post_ready=[t["post_ready"] for t in r],terminal_rejected=True))
assert summary[0]["command_sequences"]==[["18"],[],["12","18"],["12","18"],["12"]]
assert summary[4]["post_ready"][-1]==summary[8]["post_ready"][-1]==65536
assert summary[10]["raw_calls"]==0
print(json.dumps(dict(models=models,scenarios_per_model=n,identical_native_results=True,**totals,
  effective_cart_writes=0,raw_sha256=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),
  per_model=summary),indent=2))
