#!/usr/bin/env python3
"""Read stock LINKED LVGL asset bytes; output only sizes/digests, never artwork.
Candidate encodings are private in-memory round trips, not runtime implementations.
"""
import argparse, hashlib, math, re, struct, zlib
from pathlib import Path
from elftools.elf.elffile import ELFFile

def sha(data): return hashlib.sha256(data).hexdigest()

def palette_rows(raw, w, h, bpp):
    pixels=[raw[i:i+bpp] for i in range(0,len(raw),bpp)]
    palette=list(dict.fromkeys(pixels))
    n=len(palette)
    if n>256: return n,None
    bits=next(b for b in (1,2,4,8) if n<=2**b)
    ids={p:i for i,p in enumerate(palette)}
    rowlen=(w*bits+7)//8
    rows=[]
    for y in range(h):
        row=bytearray(rowlen)
        for x,p in enumerate(pixels[y*w:(y+1)*w]):
            off=x*bits
            row[off//8] |= ids[p]<<(8-bits-off%8)
        rows.append(bytes(row))
    restored=b"".join(palette[(row[x*bits//8]>>(8-bits-(x*bits)%8))&((1<<bits)-1)] for row in rows for x in range(w))
    assert restored==raw
    # conservative 12-byte header (w,h,bpp,bits,palette count, etc)
    return n,12+len(palette)*bpp+sum(map(len,rows))

def rle_rows(raw,w,h,bpp):
    rows=[]
    for y in range(h):
        row=raw[y*w*bpp:(y+1)*w*bpp]
        p=[row[i:i+bpp] for i in range(0,len(row),bpp)]
        out=bytearray(); i=0
        while i<len(p):
            n=1
            while i+n<len(p) and p[i+n]==p[i] and n<255: n+=1
            out.append(n);out.extend(p[i]);i+=n
        rows.append(bytes(out))
    restored=b"".join(row[i+1:i+1+bpp]*row[i] for row in rows for i in range(0,len(row),bpp+1))
    assert restored==raw
    # include 12-byte header and h+1 x 32-bit row offsets
    return 12+4*(h+1)+sum(map(len,rows))

def main():
    a=argparse.ArgumentParser();a.add_argument("elf",type=Path);a.add_argument("--source",type=Path,default=Path("components/images"));args=a.parse_args()
    names=re.findall(r'"([a-zA-Z0-9_]+)\.c"',(args.source/"CMakeLists.txt").read_text())
    assert len(names)==23,len(names)
    total=[0,0,0,0]; linked=0
    combined=hashlib.sha256()
    with args.elf.open("rb") as f:
        elf=ELFFile(f)
        assert elf.little_endian and elf.elfclass==32
        symbols=elf.get_section_by_name(".symtab")
        def read(name):
            choices=[s for s in symbols.get_symbol_by_name(name) or [] if s["st_info"]["type"]=="STT_OBJECT" and isinstance(s["st_shndx"],int)]
            assert len(choices)==1,(name,len(choices))
            s=choices[0];sec=elf.get_section(s["st_shndx"])
            off=s["st_value"]-sec["sh_addr"];size=s["st_size"]
            assert off>=0 and size>0 and off+size<=sec["sh_size"],name
            return sec.data()[off:off+size],s["st_value"]
        for name in names:
            source=(args.source/(name+".c")).read_text()
            w,h=(int(re.search(r"\.header\."+key+r"\s*=\s*(\d+)",source)[1]) for key in ("w","h"))
            cf=re.search(r"\.header\.cf\s*=\s*(LV_IMG_CF_[A-Z_]+)",source)[1]
            if not symbols.get_symbol_by_name(name+"_map") and not symbols.get_symbol_by_name(name):
                print("ASSET_NOT_LINKED",name)
                continue
            raw,addr=read(name+"_map");desc,_=read(name)
            linked+=1
            assert len(desc)>=12,(name,len(desc))
            header,size,pointer=struct.unpack_from("<III",desc)
            assert ((header>>10)&2047,(header>>21)&2047)==(w,h),(name,hex(header))
            assert size==len(raw) and pointer==addr,(name,size,len(raw),hex(pointer),hex(addr))
            assert len(raw)%(w*h)==0
            bpp=len(raw)//(w*h)
            assert bpp in (1,2,3,4),(name,bpp)
            pn,pal=palette_rows(raw,w,h,bpp);rle=rle_rows(raw,w,h,bpp)
            z=zlib.compress(raw,9);assert zlib.decompress(z)==raw
            zcost=12+len(z)
            print(f"ASSET {name} {w}x{h} {cf} BPP={bpp} RAW={len(raw)} COLORS={pn} PALETTE={pal} RLE={rle} ZLIB={zcost} RAW_SHA256={sha(raw)}")
            total[0]+=len(raw);total[1]+=min(len(raw),pal if pal is not None else len(raw));total[2]+=min(len(raw),rle);total[3]+=min(len(raw),zcost)
            combined.update(name.encode()+b"\0"+raw)
    print(f"ASSET_TOTAL count={linked} listed={len(names)} raw={total[0]} palette_best={total[1]} rle_best={total[2]} zlib_best={total[3]} raw_set_sha256={combined.hexdigest()}")
    assert linked>0
    print("ASSET_ROUNDTRIP_PASS")
if __name__=="__main__":main()
