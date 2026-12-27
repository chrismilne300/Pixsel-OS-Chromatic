#!/usr/bin/env python3
"""Vendor archive metadata-only inventory, hosted disposable runner.
No unzip-to-files, no code execution, no device access, no binary republishing.
"""
from pathlib import PurePosixPath
from urllib.request import Request,urlopen,HTTPRedirectHandler,build_opener
from urllib.parse import urlparse
from hashlib import sha256
from io import BytesIO
import re,zipfile

URL="https://cdn.shopify.com/s/files/1/1018/0254/1385/files/Kaico-GB-GBC-Flash-Cart-Firmware.zip?v=1787406842"
MAX_ARCHIVE=16*1024*1024
MAX_LIST=4096
MAX_OS=2*1024*1024
class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlparse(newurl)
        if u.scheme!="https" or u.hostname!="cdn.shopify.com":
            raise ValueError("unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

with build_opener(SafeRedirect()).open(Request(URL,headers={"User-Agent":"Pixsel-Chromatic-research/1.0"}),timeout=30) as f:
    if f.status!=200 or urlparse(f.geturl()).hostname!="cdn.shopify.com":
        raise ValueError("unexpected response")
    length=f.headers.get("Content-Length")
    if length is not None and int(length)>MAX_ARCHIVE:raise ValueError("archive too large")
    data=f.read(MAX_ARCHIVE+1)
if len(data)>MAX_ARCHIVE:raise ValueError("archive too large")
print("KAICO_SOURCE",URL)
print("KAICO_ARCHIVE_BYTES",len(data),"SHA256",sha256(data).hexdigest())
with zipfile.ZipFile(BytesIO(data)) as z:
    entries=z.infolist()
    if len(entries)>MAX_LIST or sum(x.file_size for x in entries)>64*1024*1024:
        raise ValueError("archive inventory bounds")
    print("KAICO_ENTRY_COUNT",len(entries))
    names=set()
    for x in entries:
        name=x.filename
        p=PurePosixPath(name)
        if (p.is_absolute() or ".." in p.parts or "\\" in name or
            any(ord(c)<32 or ord(c)>126 for c in name) or name in names):
            raise ValueError("unsafe archive name")
        names.add(name)
        print("ENTRY",name,"BYTES",x.file_size,"CRC32",f"{x.CRC:08x}")
        # Only clear vendor OS/firmware candidates, not ROM collections or games;
        # don't execute or save any raw bytes. No static compatibility claims.
        base=p.name.lower()
        if x.is_dir() or not re.fullmatch(r"(?:gbos|os|firmware|bios)(?:[-_]?v?[0-9.]+)?\.(?:gb|gbc|bin|os)",base):
            continue
        if not 0<x.file_size<=MAX_OS:raise ValueError("OS candidate bounds")
        with z.open(x) as f: payload=f.read(MAX_OS+1)
        if len(payload)!=x.file_size:raise ValueError("unexpected OS length")
        print("OS_CANDIDATE",name,"SHA256",sha256(payload).hexdigest())
        # Match known owner-visible phrases only, not dump binary strings.
        for marker in (b"KY Technology",b"System Information",b"CPLD Version",b"BIOS Version",b"OS Version",b"16.12.2016"):
            print("MARKER",name,marker.decode("ascii"),"offset",payload.find(marker))
print("KAICO_ARCHIVE_INVENTORY_PASS_NOT_COMPATIBILITY")
