"""No network/device backend. One controlled upload + independent readback.
Reuse exact beta40 WifiTarget and WifiFile_* in disposable host directories.
R42 read-only interface remains unchanged. Fixture upload grant is separate
from the read-only media capability, not a real physical write authorization.
"""
import ctypes as C
import hashlib
import io
import json
import pathlib
import tempfile
import urllib.parse
import zlib
import uuid
from pixsel_readonly import (
    Guard, FixtureReadOnlyClient, Refused, load_exact, strict_json, valid_path,
    KAICO, MEDIA_ID, MEDIA_EPOCH, ADDRESS, MAX_ROM
)

TOKEN = "X-chromagic-token"
GRANT = "X-Pixsel-Fixture-Upload"
class UploadRefused(Refused):
    pass

def valid_upload(path, data):
    valid_path(path)
    if path.count("/") != 1 or not path.startswith("GB/") or not path.isascii():
        raise UploadRefused("fixture only: precreated GB directory")
    if not path.lower().endswith((".gb", ".gbc")) or type(data) is not bytes or not 0 < len(data) <= MAX_ROM:
        raise UploadRefused("bounded ROM only")

class Reply(io.BytesIO):
    def __init__(self, body, status=200, headers=None):
        super().__init__(body)
        self.status, self.headers = status, headers or {}

def wire(x):
    return json.dumps(x, separators=(",", ":")).encode()

def header(req, name):
    return req.get_header(name.capitalize())

class Store:
    """C functions are called only with a path inside an internally-created
    private temp directory, derived from validated GB/<filename> and never
    exposed as a writable backend or arbitrary path dispatch.
    """
    def __init__(self, lib):
        self.dll = C.CDLL(str(lib))
        for name, args, result in [
            ("px_alloc", [], C.c_void_p), ("px_free", [C.c_void_p], None),
            ("WifiFile_Begin", [C.c_void_p,C.c_char_p,C.c_size_t,C.c_uint], C.c_bool),
            ("WifiFile_Write", [C.c_void_p,C.c_void_p,C.c_size_t], C.c_bool),
            ("WifiFile_Finish", [C.c_void_p], C.c_bool),
            ("WifiFile_Abort", [C.c_void_p], None)
        ]:
            f=getattr(self.dll,name);f.argtypes=args;f.restype=result

class Endpoint:
    def __init__(self, store, initial_rom=None):
        self.store=store
        self.temp=tempfile.TemporaryDirectory(prefix="r44-upload-fixture-")
        self.root=pathlib.Path(self.temp.name)
        (self.root/"GB").mkdir()
        if initial_rom is not None:
            (self.root/"GB"/"Keep.gb").write_bytes(initial_rom)
        self.epoch=1; self.id="r44-"+uuid.uuid4().hex; self.present=True
        self.token="a"*32; self.grant="b"*32
        self.requests=[]; self.writes=0; self.commits=0; self.chunks=0
        self.fault=None; self.nonce=0; self.closed=False
    def close(self):
        self.closed=True; self.temp.cleanup()
    def __enter__(self): return self
    def __exit__(self,*_): self.close()
    def snapshot(self):
        return {p.name:p.read_bytes() for p in (self.root/"GB").iterdir()}
    def bind(self): return {MEDIA_ID:self.id, MEDIA_EPOCH:str(self.epoch)}
    def media(self):
        return {"backend":KAICO,"present":self.present,"read_only":True,
                "qualification":"fixture","media_id":self.id,"epoch":self.epoch}
    def __call__(self,req,timeout=0):
        u=urllib.parse.urlsplit(req.full_url); method=req.get_method()
        self.requests.append((method,u.path))
        if self.closed or u.netloc!=ADDRESS or u.scheme!="http":
            raise UploadRefused("closed or wrong fixture address")
        if (method,u.path)==("POST","/api/session"):
            if u.query or strict_json(req.data)!={"code":"012345"}: raise UploadRefused("pair")
            return Reply(wire({"token":self.token,"api_version":1}))
        if header(req,TOKEN)!=self.token: raise UploadRefused("auth")
        if (method,u.path)==("GET","/api/media"):
            return Reply(wire(self.media()))
        if not self.present or header(req,MEDIA_ID)!=self.id or header(req,MEDIA_EPOCH)!=str(self.epoch):
            raise UploadRefused("stale or absent fixture media")
        query=urllib.parse.parse_qs(u.query,strict_parsing=True)
        if set(query)!={"path"} or len(query["path"])!=1 or not query["path"][0].startswith("/"):
            raise UploadRefused("path query")
        rel=query["path"][0][1:]
        valid_path(rel,allow_root=(u.path=="/api/list" and method=="GET"))
        h=self.bind()
        if u.path=="/api/list" and method=="GET":
            if rel not in ("","GB"): raise UploadRefused("unknown directory")
            if not rel: return Reply(wire({"name":"GB","directory":True,"size":0})+b"\n",headers=h)
            rows=[{"name":p.name,"directory":False,"size":p.stat().st_size}
                  for p in sorted((self.root/"GB").iterdir()) if not p.name.startswith(".")]
            return Reply(b"".join(wire(r)+b"\n" for r in rows),headers=h)
        if method=="PUT" and u.path=="/api/file":
            if header(req,GRANT)!=self.grant: raise UploadRefused("missing fixture write grant")
            valid_upload(rel,req.data)
            if header(req,"Content-Type")!="application/octet-stream": raise UploadRefused("content type")
            return self._put(rel,req.data,h)
        if method=="GET" and u.path in ("/api/file","/api/checksum"):
            valid_upload(rel,b"x")
            p=self.root/rel
            if not p.is_file(): raise UploadRefused("file missing")
            data=p.read_bytes()
            if self.fault=="bad_readback" and u.path=="/api/file":
                data=bytes([data[0]^1])+data[1:]
            if u.path=="/api/checksum": data=wire({"crc32":f"{zlib.crc32(data):08x}","bytes":len(data)})
            return Reply(data,headers=h)
        raise UploadRefused("route refused")
    def _put(self,rel,data,h):
        if any(p.name.casefold()==pathlib.Path(rel).name.casefold()
               for p in (self.root/"GB").iterdir()): return Reply(b'{"error":"exists"}',409,h)
        self.writes+=1; self.nonce+=1
        lib=self.store.dll; u=lib.px_alloc()
        if not u: raise UploadRefused("allocation")
        old_epoch=self.epoch
        try:
            if not lib.WifiFile_Begin(u,str(self.root/rel).encode(),len(data),self.nonce):
                raise UploadRefused("begin refused")
            for pos in range(0,len(data),2048):
                if pos and self.fault in ("cancel","write_error","timeout","epoch","absent"):
                    if self.fault=="epoch": self.epoch+=1
                    if self.fault=="absent": self.present=False
                    if self.fault=="write_error":
                        # Actual C write error: request more bytes than remaining.
                        assert not lib.WifiFile_Write(u,C.c_char_p(data),len(data))
                    raise UploadRefused("injected precommit failure")
                part=data[pos:pos+2048]
                if not lib.WifiFile_Write(u,C.c_char_p(part),len(part)):
                    raise UploadRefused("store write failed")
                self.chunks+=1
                if self.fault=="short": break
            if self.fault=="collision_at_commit": (self.root/rel).write_bytes(b"independent original")
            if self.fault=="case_collision_at_commit": (self.root/"GB"/"NEW.GB").write_bytes(b"case original")
            # FAT case-insensitivity emulation on host; exact-name collision
            # is passed to original C Finish for its own refusal check.
            name=pathlib.Path(rel).name
            if any(p.name.casefold()==name.casefold() and p.name!=name
                   for p in (self.root/"GB").iterdir()):
                raise UploadRefused("case collision at publication")
            if not self.present or self.epoch!=old_epoch: raise UploadRefused("media changed")
            if not lib.WifiFile_Finish(u): raise UploadRefused("finish refused")
            self.commits+=1
        finally:
            lib.px_free(u) # abort incomplete staging, nothing to do after success
        if self.fault=="lost_ack": raise UploadRefused("ack lost after publication")
        if self.fault=="bad_ack": return Reply(b'{"ok":false}',201,h)
        if self.fault=="epoch_after_commit": self.epoch+=1
        if self.fault=="id_after_commit": self.id="r44-replaced-fixture"
        return Reply(b'{"ok":true}',201,h)

class UploadGuard(Guard):
    """Only a pinned pre-approved PUT is added to the unchanged R42 guard.
    One dispatch; never retry/delete. Acknowledgement is not verification.
    """
    def __init__(self, endpoint):
        if type(endpoint) is not Endpoint: raise UploadRefused("host fixture required")
        super().__init__(endpoint)
        self.profile=KAICO; self.approved=None; self.dispatched=0; self.closed=False
    def __call__(self,req,timeout=0):
        if self.closed: raise UploadRefused("closed fixture session")
        if req.get_method()!="PUT": return super().__call__(req,timeout)
        u=urllib.parse.urlsplit(req.full_url)
        if u.scheme!="http" or u.netloc!=ADDRESS or u.path!="/api/file" or u.fragment:
            raise UploadRefused("PUT route refused")
        q=urllib.parse.parse_qs(u.query,strict_parsing=True)
        if set(q)!={"path"} or len(q["path"])!=1 or not q["path"][0].startswith("/"):
            raise UploadRefused("upload query refused")
        rel=q["path"][0][1:]
        if self.approved!=(rel,req.data) or not self.media or self.dispatched or header(req,TOKEN)!=self.token:
            raise UploadRefused("upload not authorized by fixture rehearsal")
        valid_upload(rel,req.data)
        self.approved=None; self.dispatched+=1
        req.add_header(MEDIA_ID,self.media["media_id"]);req.add_header(MEDIA_EPOCH,str(self.media["epoch"]))
        req.add_header(GRANT,self.transport.grant)
        with self.transport(req,timeout=timeout) as response:
            if response.status!=201 or response.headers!=self.transport.bind():
                raise UploadRefused("commit ack status or current binding refused")
            # Must also be same as originally pinned identity, not just current endpoint.
            if response.headers[MEDIA_ID]!=self.media["media_id"] or response.headers[MEDIA_EPOCH]!=str(self.media["epoch"]):
                raise UploadRefused("commit ack stale")
            body=response.read(129)
            value=strict_json(body)
            if len(body)>128 or type(value) is not dict or set(value)!={"ok"} or value["ok"] is not True:
                raise UploadRefused("commit ack schema refused")
            return io.BytesIO(body)

class FixtureUploadClient(FixtureReadOnlyClient):
    """One-shot rehearsal using exactly the upstream WifiTarget.put/read/crc
    and the unchanged R42 list/read helpers. Not an Android or device client.
    """
    def __init__(self,source,endpoint):
        self._guard=UploadGuard(endpoint)
        self._client=load_exact(source,self._guard)(ADDRESS,"012345")
        self.backend=KAICO;self.media=self._discover();self._guard.media=self.media
        self.used=False
    def transfer(self,rel,data):
        if self.used: raise UploadRefused("one-shot fixture transfer")
        self.used=True
        try:
            valid_upload(rel,data)
            parent,_,name=rel.rpartition("/")
            if any(n.casefold()==name.casefold() for n,_,_ in self.list_directory(parent)):
                raise UploadRefused("existing name")
            self._fresh()
            self._guard.approved=(rel,data)
            self._client.put(rel,data,replace=False)
            self._fresh()
            readback=self.read_rom(rel)
            if readback!=data: raise UploadRefused("byte-for-byte mismatch")
            return {"bytes":len(data),"crc32":f"{zlib.crc32(data):08x}",
                    "sha256":hashlib.sha256(data).hexdigest(),"media_id":self.media["media_id"],
                    "epoch":self.media["epoch"],"verified":True}
        finally:
            self._guard.approved=None; self._guard.closed=True
