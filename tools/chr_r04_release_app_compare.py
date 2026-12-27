#!/usr/bin/env python3
"""Data-only comparison of official merged MCU release to strict-build app hash."""
import struct
from chr_r04_release_inventory import read_url, sha
URL="https://github.com/ModRetro/oss-chromatic-console-mcu/releases/download/v4.6/merged-flash_117777e.bin"
SOURCE_DIGEST="d65884c9f73c1d26d9ffeffe12808e7495b1058e6cb643fab76e4fcc5bf80d77"
BUILD_DIGEST="71c844e2d5c6fe0f9f92945f2d6e686ebd3f10e6193224124b8f76aa7a30b5fc"
def main():
    data=read_url(URL,1024*1024)
    assert len(data)==846608 and sha(data)==SOURCE_DIGEST
    # Stock CI partition table printed offset 0x8000, factory entry 0x10000/1 MiB.
    # Validate actual released table rather than assuming the compiled layout.
    p=0x8000
    factory=[]
    while p<0x8c00:
        record=data[p:p+32]
        magic,t,sub,off,size,label,flags=struct.unpack("<HBBII16sI",record)
        if magic in (0xffff,0xebeb):break
        assert magic==0x50aa
        name=label.rstrip(b"\0").decode("ascii")
        print("PARTITION",name,t,sub,hex(off),hex(size),hex(flags))
        if t==0 and sub==0 and name=="factory":factory.append((off,size))
        p+=32
    assert factory==[(0x10000,0x100000)],"Unexpected factory layout"
    off,size=factory[0]
    app=data[off:]
    assert len(app)==0xbeb10 and len(app)<=size and app[0]==0xe9
    digest=sha(app)
    print("RELEASE_FACTORY_APP_BYTES="+str(len(app)))
    print("RELEASE_FACTORY_APP_SHA256="+digest)
    print("STRICT_SOURCE_BUILD_APP_SHA256="+BUILD_DIGEST)
    print("BYTE_EQUIVALENCE="+("MATCH" if digest==BUILD_DIGEST else "DIFFERENT"))
    print("DATA_ONLY_COMPARISON_PASS")
if __name__=="__main__":main()
