"""R24: tests only; adapt the pinned R12 sender without another wire protocol.
Caller supplies a prepared ROM name, size and SHA-256. Loopback only; source
is staged in a private temporary file so the expected bytes are sent.
No Android build, Chromatic, radio, cart/SD, save or firmware action.
"""
import argparse
import ast
from contextlib import redirect_stdout
import hashlib
import hmac
import http.client
import io
import ipaddress
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace

R12_BLOB = "98b62dc7ab18beff76f7b51840953c96aa7f9655"
UPSTREAM_PIN = "f38b41dc689741e7a51eb4917077999e754c0600"
UPSTREAM_BLOB = "0fbd462ffd5b26cac2d6eb919fb8f95fee223e5a"
PAYLOAD = bytes(((i*29) ^ (i>>8)) & 255 for i in range(32768))
SHA = hashlib.sha256(PAYLOAD).hexdigest()

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def load_prior(path):
    raw = path.read_bytes()
    assert git_blob(raw) == R12_BLOB
    ns = {"__name__": "chr_r12_reuse"}
    exec(compile(raw, str(path), "exec"), ns)
    return ns

class PreflightError(ValueError):
    pass

def prepared_bytes(path, expected_size, expected_sha):
    """No title or art in the historical ROM-only wire request."""
    suffix = path.suffix
    if suffix not in (".gb", ".gbc"):
        raise PreflightError("Only a prepared lowercase .gb/.gbc filename is supported")
    # Reject filename sanitation instead of silently renaming user's payload.
    wire_name = ((re.sub(r"[^A-Za-z0-9_. -]", "_", path.stem)[:59]
                  .strip(". ") or "game") + suffix)
    if wire_name != path.name:
        raise PreflightError("Upstream would change the prepared filename")
    if type(expected_size) is not int or not 336 <= expected_size <= 4*1024*1024:
        raise PreflightError("Invalid prepared ROM size")
    if not isinstance(expected_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha):
        raise PreflightError("Expected SHA-256 must be canonical lowercase hex")
    with path.open("rb") as file:
        data = file.read(expected_size + 1)
    if len(data) != expected_size or not hmac.compare_digest(hashlib.sha256(data).hexdigest(), expected_sha):
        raise PreflightError("ROM bytes do not match prepared identity")
    return data

def strict_extract(path):
    """Use exact original send_rom AST except missing digest success branch."""
    raw = path.read_bytes()
    assert git_blob(raw) == UPSTREAM_BLOB
    tree = ast.parse(raw.decode("utf-8"))
    nodes = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))
             and node.name in ("Error", "send_rom")]
    assert [node.name for node in nodes] == ["Error", "send_rom"]
    candidates = [node for node in ast.walk(nodes[1]) if isinstance(node, ast.If)
                  and isinstance(node.test, ast.Name) and node.test.id == "verified"]
    assert len(candidates) == 1
    branch = candidates[0]
    assert len(branch.orelse) == 1 and isinstance(branch.orelse[0], ast.Expr)
    assert ast.literal_eval(branch.orelse[0].value.args[0]) == (
        "The ROM arrived. Check the Chromatic for the save result.")
    branch.orelse = ast.parse(
        'raise Error("The verified transfer digest is missing; do not commit.")').body
    def only_loopback(host, port, **kwargs):
        assert host == "127.0.0.1" and port == 8770, "Physical/remote network prohibited"
        return http.client.HTTPSConnection(host, port, **kwargs)
    http_stub = SimpleNamespace(client=SimpleNamespace(
        HTTPSConnection=only_loopback, HTTPException=http.client.HTTPException))
    ns = dict(hashlib=hashlib, hmac=hmac, http=http_stub, ipaddress=ipaddress,
              os=os, re=re, ssl=ssl)
    module = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    exec(compile(module, "<pinned original sender + mandatory digest>", "exec"), ns)
    return ns["send_rom"], ns["Error"]

def send_fixture(sender, code, path, size, sha):
    # User app's future prepared transfer passes path/size/digest. Not an upload
    # implementation for metadata; this tests the existing ROM-only channel.
    data = prepared_bytes(path, size, sha)
    with tempfile.TemporaryDirectory(prefix="r24-immutable-rom-") as d:
        stage = Path(d) / path.name
        with stage.open("xb") as stream:
            stream.write(data)
        stage.chmod(0o400)
        sender(SimpleNamespace(address="127.0.0.1", rom=stage, code=code))
        assert stage.read_bytes() == data

def run_tests(prior, sender, error):
    with tempfile.TemporaryDirectory(prefix="r24-link-tls-") as d:
        tmp = Path(d)
        cert, key = tmp/"cert.pem", tmp/"key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes",
                        "-days","1","-subj","/CN=CHR-R24-loopback",
                        "-keyout",str(key),"-out",str(cert)],
                       capture_output=True,check=True)
        code = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()[:20]
        gb = tmp/"CHR12_test.gb"; gb.write_bytes(PAYLOAD)
        gbc = tmp/"Other game.gbc"; gbc.write_bytes(PAYLOAD)
        suffix = tmp/"Metadata.pxa"; suffix.write_bytes(PAYLOAD)
        unsafe = tmp/"ROM+name.gb"; unsafe.write_bytes(PAYLOAD)
        uppercase = tmp/"Game.GB"; uppercase.write_bytes(PAYLOAD)
        longname = tmp/("a"*60 + ".gb"); longname.write_bytes(PAYLOAD)
        changed = tmp/"Changed.gb"; changed.write_bytes(PAYLOAD[:-1]+bytes([PAYLOAD[-1]^1]))
        for name, file, size, sha, expected in [
            ("changed-name",unsafe,len(PAYLOAD),SHA,"change the prepared filename"),
            ("uppercase-suffix",uppercase,len(PAYLOAD),SHA,"lowercase"),
            ("long-name",longname,len(PAYLOAD),SHA,"change the prepared filename"),
            ("metadata-is-not-ROM",suffix,len(PAYLOAD),SHA,"lowercase"),
            ("bad-identity",gb,len(PAYLOAD),"0"*63,"canonical lowercase"),
            ("short-identity",gb,335,SHA,"Invalid prepared ROM size"),
            ("same-size-changed",changed,len(PAYLOAD),SHA,"ROM bytes do not match"),
            ("larger-than-manifest",gb,len(PAYLOAD)-1,SHA,"ROM bytes do not match"),
        ]:
            try: prepared_bytes(file,size,sha)
            except PreflightError as exc: assert expected in str(exc),(name,str(exc))
            else: raise AssertionError(name)
            print("PRECHECK",name,"PASS no send")

        for name, mode, file, supplied_code, expected_err, expected_events in [
            ("verified-rom","good",gb,code,None,["Ask","Upload"]),
            ("verified-gbc-unchanged-name","good",gbc,code,None,["Ask","Upload"]),
            ("wrong-certificate","good",gb,"0"*20,"code did not match",[]),
            ("ask-rejected","reject",gb,code,"could not accept",["Ask"]),
            ("wrong-digest","bad-digest",gb,code,"different ROM checksum",["Ask","Upload"]),
            ("missing-digest-regression","empty-digest",gb,code,"digest is missing",["Ask","Upload"]),
        ]:
            server=prior["LoopbackServer"](("127.0.0.1",8770),prior["Endpoint"])
            server.events=[]; server.mode=mode
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(cert,key)
            server.socket=ctx.wrap_socket(server.socket,server_side=True)
            t=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":.05},daemon=True)
            t.start()
            log=io.StringIO()
            observed=None
            try:
                with redirect_stdout(log):
                    try: send_fixture(sender,supplied_code,file,len(PAYLOAD),SHA)
                    except error as exc: observed=str(exc)
                if expected_err is None:
                    assert observed is None,observed
                    assert f"SHA-256 {SHA}" in log.getvalue()
                else:
                    assert observed and expected_err in observed,(name,observed)
                assert [e[0] for e in server.events] == expected_events, server.events
                if "Upload" in expected_events:
                    upload=server.events[-1]
                    assert upload[1] == file.name
                    assert upload[2] == PAYLOAD
                assert file.read_bytes() == PAYLOAD
                print("TLS",name,"PASS","events="+",".join(expected_events),"error="+str(observed))
            finally:
                server.shutdown(); server.server_close(); t.join(2)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("r12_runner",type=Path)
    ap.add_argument("upstream_source",type=Path)
    args=ap.parse_args()
    prior=load_prior(args.r12_runner)
    sender,error=strict_extract(args.upstream_source)
    print("PRIOR_BLOB",R12_BLOB,"UPSTREAM",UPSTREAM_PIN,UPSTREAM_BLOB)
    run_tests(prior,sender,error)
    print("R24_SEND_PREFLIGHT_PASS: 8 prechecks + 6 TLS loopback cases; no real hardware or wireless transfers")

if __name__=="__main__":
    main()
