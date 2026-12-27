#!/usr/bin/env python3
"""Hosted data-only inventory of exact public ModRetro GitHub releases.
No installer execution, firmware upload, device detection, secrets or auth.
Do not treat release assets as proof of equivalence to installed device.
"""
import hashlib
import io
import json
import subprocess
import urllib.request
import urllib.parse
import zipfile

PINNED = [
 ("oss-chromatic-console-mcu","v4.6","63ed3b62b16768ad2415c9e3b865b438ca40fcc6"),
 ("oss-chromatic-console-fpga","v18.14","a01aa375147943cbcd4a41f41585220d55e0c28a"),
]
CAP = 32*1024*1024
HOSTS = {"api.github.com","github.com","release-assets.githubusercontent.com",
         "objects.githubusercontent.com","github-releases.githubusercontent.com"}
def validate_url(url):
    p=urllib.parse.urlparse(url)
    if p.scheme!="https" or p.hostname not in HOSTS or p.username or p.password or p.port not in (None,443):
        raise ValueError("unexpected download host")
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        validate_url(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
OPENER=urllib.request.build_opener(Redirect)
def read_url(url,limit):
    validate_url(url)
    req=urllib.request.Request(url,headers={"User-Agent":"Pixsel-CHR-R04-public-release-inventory"})
    with OPENER.open(req,timeout=60) as res:
        validate_url(res.geturl())
        data=res.read(limit+1)
    if len(data)>limit: raise ValueError("asset over limit")
    return data
def sha(data): return hashlib.sha256(data).hexdigest()
def main():
    for repo,tag,pin in PINNED:
        prefix=f"https://github.com/ModRetro/{repo}"
        result=subprocess.check_output(["git","ls-remote",prefix+".git",
             "refs/tags/"+tag,"refs/tags/"+tag+"^{}"],text=True,timeout=60)
        refs=dict((name,h) for h,name in (line.split() for line in result.splitlines()))
        actual=refs.get("refs/tags/"+tag+"^{}",refs.get("refs/tags/"+tag))
        print("TAG",repo,tag,actual,flush=True)
        if actual!=pin: raise ValueError("tag commit mismatch")
        url=f"https://api.github.com/repos/ModRetro/{repo}/releases/tags/{tag}"
        r=json.loads(read_url(url,2*1024*1024))
        if r["tag_name"]!=tag or r["draft"] or r["prerelease"]: raise ValueError("not stable pinned release")
        print("RELEASE",r["id"],r["published_at"],r["html_url"],flush=True)
        if not r["assets"]: raise ValueError("no named release assets")
        for a in r["assets"]:
            url=a["browser_download_url"]
            if not url.startswith(prefix+"/releases/download/"+tag+"/"):
                raise ValueError("asset URL outside pinned release")
            if not 0<a["size"]<=CAP: raise ValueError("invalid asset size")
            data=read_url(url,CAP)
            digest=sha(data)
            if len(data)!=a["size"]: raise ValueError("asset size mismatch")
            if a.get("digest") and a["digest"]!="sha256:"+digest:
                raise ValueError("release digest mismatch")
            print("ASSET",json.dumps({"id":a["id"],"name":a["name"],"size":len(data),
              "sha256":digest,"api_digest":a.get("digest"),"url":url}),flush=True)
            if a["name"].lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    if len(z.infolist())>128 or sum(x.file_size for x in z.infolist())>CAP:
                        raise ValueError("archive bound exceeded")
                    for i in z.infolist():
                        if i.is_dir():continue
                        with z.open(i) as member:
                            b=member.read(CAP+1)
                        if len(b)!=i.file_size or len(b)>CAP:raise ValueError("member size mismatch")
                        print("MEMBER",json.dumps({"name":i.filename,"size":len(b),"sha256":sha(b)}),flush=True)
        print("RELEASE_INVENTORY_PASS",repo,tag,flush=True)
if __name__=="__main__": main()
