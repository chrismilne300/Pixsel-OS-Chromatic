"""Compose R24 preflight with R12 ROM-only loopback, not a device transfer."""
from pathlib import Path
import sys,io,json,ssl,subprocess,tempfile,threading
from contextlib import redirect_stdout
from prepare_game import *
from strict_sender_fixture import load_prior,strict_extract,send_fixture
rompath,artpath,priorpath,upstreampath=map(Path,sys.argv[1:])
rom=rompath.read_bytes()
p=prepare_game(rom=rom,source_filename=rompath.name,proposed_path="GBC/"+rompath.name,
    title="Milo - Bedtime",image_bytes=artpath.read_bytes())
prior=load_prior(priorpath);sender,error=strict_extract(upstreampath)
# Exact R12 mock is intentionally limited to 32 KiB. The earlier actual 256 KiB
# fixture was rejected by that mock. Expand ONLY the local fixture ceiling,
# not a device receiver or real transfer protocol.
source=priorpath.read_text()
assert source.count("assert n <= 32768")==1
exec(compile(source.replace("assert n <= 32768","assert n <= 4*1024*1024"),str(priorpath),"exec"),prior)
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d);cert=tmp/"cert.pem";key=tmp/"key.pem"
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=CHR-R24-local","-keyout",str(key),"-out",str(cert)],capture_output=True,check=True)
    code=digest(ssl.PEM_cert_to_DER_cert(cert.read_text()))[:20]
    local=tmp/p.source_filename;local.write_bytes(p.rom)
    server=prior["LoopbackServer"](("127.0.0.1",8770),prior["Endpoint"]);server.events=[];server.mode="good"
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(cert,key);server.socket=ctx.wrap_socket(server.socket,server_side=True)
    t=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.05},daemon=True);t.start()
    try:
        log=io.StringIO()
        with redirect_stdout(log):send_fixture(sender,code,local,len(p.rom),digest(p.rom))
        assert [v[0] for v in server.events]==["Ask","Upload"]
        upload=server.events[-1]
        assert upload[1]==p.source_filename and upload[2]==rom
        assert f"SHA-256 {digest(rom)}" in log.getvalue()
        assert local.read_bytes()==rom and p.cover is not None
        print(json.dumps({"fixture":"actual owner Milo build + owner artwork","prepared":p.receipt(),
          "loopback_rom_received_sha256":digest(upload[2]),"loopback_rom_filename":upload[1],"events":["Ask","Upload"],
          "cover_transmitted":False,"custom_title_transmitted":False,"destination_folder_transmitted":False,
          "loopback_only":True,"mock_ceiling_changed_from":32768,"mock_ceiling_to":4194304,"physical_writes":0},indent=2))
    finally:server.shutdown();server.server_close();t.join(2)
