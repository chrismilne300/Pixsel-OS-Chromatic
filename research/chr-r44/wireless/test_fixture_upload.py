#!/usr/bin/env python3
"""Pinned source + opaque C ABI + R42 guard + upstream WifiTarget rehearsal."""
import hashlib, json, pathlib, subprocess, sys, tempfile
if len(sys.argv)!=6:
    raise SystemExit("usage: test_fixture_upload.py <r42 dir> <upstream dir> <lib.py> <PXR36C.gb> <PXR37C.gb>")
r42, upstream, libpy, input36, input37=map(pathlib.Path,sys.argv[1:])
sys.path.insert(0,str(r42))
from fixture_upload import Endpoint,Store,FixtureUploadClient,UploadRefused,Refused
HERE=pathlib.Path(__file__).resolve().parent
def blob(path):
    b=path.read_bytes()
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
for name,pin in [("wifi_file_store.c","ee10c01f3be705e5a434d24104c688d2496a81a1"),("wifi_file_store.h","01aa305de052172e0d7151688953c447542e9336")]:
    assert blob(upstream/name)==pin
assert blob(libpy)=="4fc52915ef4a624667d9b08b0eb717f54f165163"
rom36,rom37=input36.read_bytes(),input37.read_bytes()
assert [hashlib.sha256(x).hexdigest() for x in (rom36,rom37)]==["b1524504907ebf8539d3a8fa268a40212b8e1257d3f2e1bac683d5a190706c59","a9f121c8b4d59adff8fd3659468a0fc0da2cf1e7d51669d3b3aeceeeed22acf7"]
results=[]
def deny(call):
    try: call()
    except (Refused, OSError): return
    raise AssertionError("accepted forbidden operation")
def check(name,fn):
    data=fn();results.append({"case":name,**data});print("PASS",name)
with tempfile.TemporaryDirectory(prefix="r44-compile-") as tmp:
    so=pathlib.Path(tmp)/"store.so"
    subprocess.run(["gcc","-std=c11","-D_POSIX_C_SOURCE=200809L","-Wall","-Wextra","-Werror","-fPIC","-shared","-I"+str(upstream),str(upstream/"wifi_file_store.c"),str(HERE/"store_shim.c"),"-o",str(so)],check=True)
    store=Store(so)
    def positive(rom,filename):
        with Endpoint(store,rom36) as ep:
            client=FixtureUploadClient(libpy,ep)
            receipt=client.transfer("GB/"+filename,rom)
            assert ep.snapshot()=={"Keep.gb":rom36,filename:rom}
            assert ep.writes==ep.commits==client._guard.dispatched==1
            assert ep.chunks==16
            deny(lambda:client.transfer("GB/second.gb",rom))
            assert ep.commits==1
            assert all(m in ("GET","POST","PUT") for m,p in ep.requests)
            return {"receipt":receipt,"requests":len(ep.requests),"chunks":ep.chunks,"commits":ep.commits}
    check("PXR36C original upload",lambda:positive(rom36,"PXR36C.gb"))
    check("PXR37C original long filename",lambda:positive(rom37,"Pixsel Research Test 37C.gb"))
    def reject_path(path,data=rom37):
        with Endpoint(store,rom36) as ep:
            client=FixtureUploadClient(libpy,ep)
            deny(lambda:client.transfer(path,data))
            assert ep.snapshot()=={"Keep.gb":rom36} and ep.writes==ep.commits==0
            return {"writes":ep.writes}
    for name,path,data in [
        ("existing exact","GB/Keep.gb",rom37),("existing casefold","GB/KEEP.GB",rom37),
        ("traversal","GB/../escape.gb",rom37),("unexpected directory","GBC/new.gb",rom37),
        ("save extension","GB/new.sav",rom37),("empty ROM","GB/new.gb",b""),
        ("hidden staging target","GB/.cmwifi-1.gb",rom37),
    ]:check(name,lambda path=path,data=data:reject_path(path,data))
    def fault_case(fault):
        with Endpoint(store,rom36) as ep:
            client=FixtureUploadClient(libpy,ep);ep.fault=fault
            deny(lambda:client.transfer("GB/new.gb",rom37))
            snap=ep.snapshot()
            assert not any(n.startswith(".cmwifi-") for n in snap)
            assert snap["Keep.gb"]==rom36
            if fault=="collision_at_commit":
                assert snap["new.gb"]==b"independent original" and ep.commits==0
            elif fault=="case_collision_at_commit":
                assert snap["NEW.GB"]==b"case original" and "new.gb" not in snap and ep.commits==0
            elif fault in ("lost_ack","bad_ack","bad_readback","epoch_after_commit","id_after_commit"):
                assert snap["new.gb"]==rom37 and ep.commits==1
            else:
                assert snap=={"Keep.gb":rom36} and ep.commits==0
            assert ep.writes==1 and client._guard.dispatched==1
            deny(lambda:client.transfer("GB/new.gb",rom37))
            assert ep.writes==1
            return {"chunks":ep.chunks,"commits":ep.commits,"staging_files":0}
    for f in ["cancel","timeout","write_error","short","epoch","absent","collision_at_commit","case_collision_at_commit","lost_ack","bad_ack","bad_readback","epoch_after_commit","id_after_commit"]:
        check(f,lambda f=f:fault_case(f))
    def stale():
        with Endpoint(store,rom36) as ep:
            client=FixtureUploadClient(libpy,ep); ep.epoch+=1
            deny(lambda:client.transfer("GB/new.gb",rom37));assert ep.writes==0
            return {"writes":0}
    check("stale before upload",stale)
    def replaced():
        with Endpoint(store,rom36) as ep:
            client=FixtureUploadClient(libpy,ep)
            ep.id="r44-new-media"
            deny(lambda:client.transfer("GB/new.gb",rom37));assert ep.writes==0
            return {"writes":0}
    check("changed media ID before upload",replaced)
    def unapproved():
        with Endpoint(store,rom36) as ep:
            client=FixtureUploadClient(libpy,ep)
            deny(lambda:client._client.put("GB/new.gb",rom37))
            assert ep.writes==0
            return {"writes":0}
    check("unapproved direct PUT blocked",unapproved)
    def physical():
        deny(lambda:FixtureUploadClient(libpy,lambda *_:None))
        return {"writes":0}
    check("arbitrary backend refused",physical)
receipt={"cases":len(results),"results":results,"physical_io":False,"real_network":False,"original_rom_inputs":2}
(HERE/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
print("TOTAL",len(results))
