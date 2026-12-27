#!/usr/bin/env python3
"""Check all linked map hashes in a disposable firmware. No asset exports."""
import hashlib, re, struct, sys
from pathlib import Path
from elftools.elf.elffile import ELFFile
from chr_r07_generate import ASSETS
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(blob):
    magic,w,h,p=struct.unpack_from("<4sHHB",blob)
    assert magic==b"R7RL" and (w,h)==(143,106) and p in (2,3)
    assert blob[9:12]==b"\0"*3
    offs=struct.unpack_from("<"+"I"*(h+1),blob,12);payload=blob[12+4*(h+1):]
    assert offs[0]==0 and offs[-1]==len(payload)
    raw=bytearray()
    for a,b in zip(offs,offs[1:]):
        assert a<b<=len(payload) and (b-a)%(p+1)==0
        row=bytearray()
        for i in range(a,b,p+1):
            assert payload[i];row+=payload[i+1:i+1+p]*payload[i]
        assert len(row)==w*p;raw+=row
    return bytes(raw),p
def main():
    baseline=Path(sys.argv[2]).read_text();expected={}
    for name,w,h,cf,p,n,digest in re.findall(r" ASSET (\w+) (\d+)x(\d+) (\w+) BPP=(\d+) RAW=(\d+).*? RAW_SHA256=([a-f0-9]{64})",baseline):
        key=(int(w),int(h),cf,int(p),int(n),digest)
        assert name not in expected or expected[name]==key
        expected[name]=key
    assert len(expected)==23
    with open(sys.argv[1],"rb") as f:
        e=ELFFile(f);assert e.elfclass==32 and e.little_endian
        st=e.get_section_by_name(".symtab")
        def read(name):
            ss=[s for s in st.get_symbol_by_name(name) or [] if s["st_info"]["type"]=="STT_OBJECT" and isinstance(s["st_shndx"],int)]
            assert len(ss)==1,(name,len(ss))
            s=ss[0];sec=e.get_section(s["st_shndx"]);off=s["st_value"]-sec["sh_addr"];n=s["st_size"]
            assert off>=0 and n>0 and off+n<=sec["sh_size"]
            return sec.data()[off:off+n],s["st_value"]
        total=0;combined=hashlib.sha256()
        for name,(w,h,cf,p,n,digest) in expected.items():
            blob,addr=read(name+"_map");desc,_=read(name)
            head,size,ptr=struct.unpack_from("<III",desc)
            assert ((head>>10)&2047,(head>>21)&2047)==(w,h) and size==len(blob) and ptr==addr
            # LVGL v8 colour format enumeration: RAW_ALPHA=2, RAW_CHROMA_KEYED=3,
            # TRUE_COLOR=4, TRUE_COLOR_ALPHA=5, TRUE_COLOR_CHROMA_KEYED=6.
            expected_cf={"LV_IMG_CF_TRUE_COLOR":4,"LV_IMG_CF_TRUE_COLOR_ALPHA":5,"LV_IMG_CF_TRUE_COLOR_CHROMA_KEYED":6}[cf]
            if name in ASSETS:
                assert head&31==(2 if p==3 else 3),(name,head&31)
                raw,bpp=decode(blob);assert bpp==p
            else:
                assert head&31==expected_cf,(name,head&31)
                raw=blob
            assert len(raw)==n and sha(raw)==digest,(name,len(raw),sha(raw))
            total+=size;combined.update(name.encode()+b"\0"+raw)
            print(f"R07_LINK_ASSET {name} linked_bytes={size} raw_sha256={digest}")
        assert combined.hexdigest()=="892a49b513627d8a62b964d10f83360f3832d9f8bdd15e7b3e71c6f6f9fb44b3"
        print(f"R07_LINK_ASSETS_PASS total={total} raw_set_sha256={combined.hexdigest()}")
if __name__=="__main__":main()
