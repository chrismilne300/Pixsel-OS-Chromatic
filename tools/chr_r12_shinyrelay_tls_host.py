"""Host-only exact Shiny Relay local Wi-Fi sender, synthetic TLS loopback.
No actual console, radio, firmware, cart/SD, save, or arbitrary remote address.
Only the audited send_rom and Error definitions are executed after Git blob gate.
"""
import argparse
import ast
from contextlib import redirect_stdout
import hashlib
import hmac
import http.client
import http.server
import io
import ipaddress
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import tempfile
import threading
from types import SimpleNamespace

PIN = "f38b41dc689741e7a51eb4917077999e754c0600"
BLOB = "0fbd462ffd5b26cac2d6eb919fb8f95fee223e5a"
SOURCE_URL = f"https://raw.githubusercontent.com/twodayslate/shinyrelay/{PIN}/tools/chromatic_airdrop.py"
PAYLOAD = bytes(((i*29) ^ (i>>8)) & 255 for i in range(32768)) # non-bootable original bytes
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()
DIAGNOSTIC_SHA = "5651bcd834dd057983515cbff29e2b54ac63ee0722cc3bc5bd2ff3a0202a334c"

def extract_sender(source):
    raw = source.read_bytes() if source else subprocess.run(
        ["curl", "-fsSL", "--max-time", "30", SOURCE_URL],
        check=True, capture_output=True).stdout
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == BLOB
    tree = ast.parse(raw.decode())
    nodes = [n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in {"Error","send_rom"}]
    assert [n.name for n in nodes] == ["Error","send_rom"]
    namespace = dict(hashlib=hashlib, hmac=hmac, http=http, ipaddress=ipaddress,
                     os=os,re=re,ssl=ssl)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"<pinned upstream sender>","exec"),namespace)
    print("SOURCE_BLOB",BLOB,"PIN",PIN,flush=True)
    return namespace["send_rom"],namespace["Error"]

class LoopbackServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class Endpoint(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self,*args):
        pass
    def reply(self,status,body=b""):
        self.send_response(status); self.send_header("Content-Length",str(len(body))); self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        event = self.server.events
        if self.path == "/Ask":
            n = int(self.headers.get("Content-Length","0")); assert n == 0
            event.append(("Ask",))
            return self.reply(403 if self.server.mode == "reject" else 200)
        if self.path == "/Upload":
            n = int(self.headers["Content-Length"]); assert n <= 32768
            payload = self.rfile.read(n)
            name = self.headers["X-Chromatic-File"]
            event.append(("Upload",name,payload))
            digest = hashlib.sha256(payload).hexdigest().upper().encode()
            if self.server.mode=="bad-digest": digest = b"0"*64
            if self.server.mode=="empty-digest": digest = b""
            return self.reply(200,digest)
        self.reply(404)

def run_case(sender,error,certificate,key,path,name,mode,code,expected_error,expected_events):
    server=LoopbackServer(("127.0.0.1",8770),Endpoint)
    server.events=[]; server.mode=mode
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(certificate,key)
    server.socket=ctx.wrap_socket(server.socket,server_side=True)
    t=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.05},daemon=True)
    t.start()
    log=io.StringIO()
    observed=None
    try:
        with redirect_stdout(log):
            try: sender(SimpleNamespace(address="127.0.0.1",rom=path,code=code))
            except error as exc: observed=str(exc)
        if expected_error is None: assert observed is None, observed
        else: assert observed and expected_error in observed, observed
        assert [e[0] for e in server.events] == expected_events, server.events
        if "Upload" in expected_events:
            upload=server.events[-1]
            assert upload[1] == "CHR12_test.gb", upload[1]
            assert upload[2] == PAYLOAD
        if mode=="good" and expected_error is None:
            assert f"SHA-256 {DIGEST}" in log.getvalue()
        if mode=="empty-digest":
            assert "The ROM arrived" in log.getvalue() and "SHA-256" not in log.getvalue()
        print("CASE",name,"PASS","events="+",".join(expected_events),"error="+str(observed))
        if "Upload" in expected_events: print("READBACK",len(upload[2]),hashlib.sha256(upload[2]).hexdigest())
    finally:
        server.shutdown(); server.server_close(); t.join(2)

def main():
    global PAYLOAD, DIGEST
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--local-verified-source",type=Path)
    ap.add_argument("--original-diagnostic",type=Path,help="Exact user-owned EverBoy A21 GB fixture; 32768-byte SHA gate")
    args=ap.parse_args()
    kind="non-bootable deterministic bytes"
    if args.original_diagnostic:
        assert args.original_diagnostic.is_file() and args.original_diagnostic.stat().st_size == 32768
        candidate=args.original_diagnostic.read_bytes()
        assert hashlib.sha256(candidate).hexdigest()==DIAGNOSTIC_SHA
        PAYLOAD=candidate; DIGEST=DIAGNOSTIC_SHA; kind="exact EverBoy A21 diagnostic GB"
    print("PAYLOAD",kind,len(PAYLOAD),DIGEST,flush=True)
    sender,error=extract_sender(args.local_verified_source)
    with tempfile.TemporaryDirectory(prefix="chr-r12-shinyrelay-tls-") as d:
        tmp=Path(d); cert=tmp/"cert.pem"; key=tmp/"key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=CHR-R12-local-fixture","-keyout",str(key),"-out",str(cert)],capture_output=True,check=True)
        der=ssl.PEM_cert_to_DER_cert(cert.read_text())
        code=hashlib.sha256(der).hexdigest()[:20]
        gb=tmp/"CHR12+test.gb"; gb.write_bytes(PAYLOAD)
        for name,mode,c,err,events in [
            ("verified","good",code,None,["Ask","Upload"]),
            ("wrong-certificate","good","0"*20,"code did not match",[]),
            ("ask-rejected","reject",code,"could not accept",["Ask"]),
            ("wrong-receiver-digest","bad-digest",code,"different ROM checksum",["Ask","Upload"]),
            ("empty-digest-upstream-accepts","empty-digest",code,None,["Ask","Upload"])]:
            run_case(sender,error,cert,key,gb,name,mode,c,err,events)
        for suffix in (".sms",".nes"):
            bad=tmp/("CHR12_test"+suffix); bad.write_bytes(PAYLOAD)
            run_case(sender,error,cert,key,bad,"unsupported-"+suffix,"good",code,"Choose a .gb or .gbc file",[])
        short=tmp/"too-short.gb"; short.write_bytes(b"x"*335)
        run_case(sender,error,cert,key,short,"undersized","good",code,"between 336 bytes",[])
    print("CHR_R12_TLS_LOOPBACK_PASS 8 cases; actual sender, simulated receiver, payload kind="+kind+"; no RF/device/SD")
if __name__=="__main__":
    main()
