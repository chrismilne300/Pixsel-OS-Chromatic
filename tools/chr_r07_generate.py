#!/usr/bin/env python3
"""Disposable source transformation. No generated artwork is retained or published."""
import hashlib, re, struct, sys
from pathlib import Path
ASSETS={
"menu_controls":("LV_IMG_CF_TRUE_COLOR_CHROMA_KEYED",2,"e3cf057026b9e805924defadebed93d65f0fbcd6b03451bdaed832c4e136e1ad"),
"menu_display":("LV_IMG_CF_TRUE_COLOR_CHROMA_KEYED",2,"134a8ad3ef553c28b1818301a9c038d8c3976f4555ae4510ec4b94acab9530a4"),
"menu_palette":("LV_IMG_CF_TRUE_COLOR_CHROMA_KEYED",2,"d27f40731f5c59a7c3d07560be7e61250a3032b0a80e6ffb27fabaa91847dbcc"),
"menu_palette_gbc":("LV_IMG_CF_TRUE_COLOR_ALPHA",3,"5abfa0ab7ca0ef9064faab3927df4301ce44465a6b3bbf34f2239484f9e79726"),
"menu_status":("LV_IMG_CF_TRUE_COLOR_CHROMA_KEYED",2,"b29b60e45dc321404a1b2bda84e1ec420323e7440d64b7594098229a453c3129"),
"menu_system":("LV_IMG_CF_TRUE_COLOR_CHROMA_KEYED",2,"d4f07224db40771ebe89d1091552cbfefad762c2a18889bfd516b5727222e52d")}
W,H=143,106
def encode(raw,p):
    offsets=[0];payload=bytearray()
    for y in range(H):
        pixels=[raw[i:i+p] for i in range(y*W*p,(y+1)*W*p,p)]
        i=0
        while i<W:
            n=1
            while i+n<W and n<255 and pixels[i+n]==pixels[i]:n+=1
            payload.extend(bytes([n])+pixels[i]);i+=n
        offsets.append(len(payload))
    return struct.pack("<4sHHB3x",b"R7RL",W,H,p)+struct.pack("<"+"I"*len(offsets),*offsets)+payload
def sha(b):return hashlib.sha256(b).hexdigest()
def text_bytes(b):return "\n".join("  "+",".join(f"0x{x:02x}" for x in b[i:i+24])+"," for i in range(0,len(b),24))
def emit(name,cf,b):
    return f'#include "lvgl.h"\n#if LV_COLOR_DEPTH != 16 || LV_COLOR_16_SWAP != 0\n#error "R07 wrong colour layout"\n#endif\nconst LV_ATTRIBUTE_MEM_ALIGN LV_ATTRIBUTE_LARGE_CONST uint8_t {name}_map[]={{\n{text_bytes(b)}\n}};\nconst lv_img_dsc_t {name}={{.header={{.cf={cf},.w={W},.h={H}}},.data_size=sizeof({name}_map),.data={name}_map}};\n'
def main():
    root=Path(sys.argv[1]);host=Path(sys.argv[2]);host.mkdir(parents=True,exist_ok=True)
    images=root/"components/images"
    # Fail closed on transformations or direct map references outside image sources.
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in (".c",".h",".cpp") or any(x in path.parts for x in ("build","managed_components",".git")) or images in path.parents: continue
        text=path.read_text(errors="replace")
        if re.search(r"\blv_img_set_(?:angle|zoom)\s*\(",text):
            raise RuntimeError(f"unqualified image transform: {path.relative_to(root)}")
        for name in ASSETS:
            if re.search(r"\b"+name+r"_map\b",text):raise RuntimeError(f"direct map reference {name} {path}")
    rawtotal=packedtotal=0
    for name,(cf,p,expected) in ASSETS.items():
        path=images/(name+".c");source=path.read_text()
        assert all(int(re.search(r"\.header\."+k+r"\s*=\s*(\d+)",source)[1])==v for k,v in (("w",W),("h",H)))
        assert re.search(r"\.header\.cf\s*=\s*"+cf+r"\b",source)
        body=re.search(r"\b"+name+r"_map\[\]\s*=\s*\{(.*?)\};",source,re.S)[1]
        # The only accepted branch is byte-identical to the prior linked ELF.
        branches=re.split(r"^\s*#\s*(?:if|elif|else|endif).*?$",body,flags=re.M)
        candidates=[]
        for branch in branches:
            clean=re.sub(r"/\*.*?\*/|//[^\n]*","",branch,flags=re.S)
            vals=re.findall(r"\b0[xX]([0-9a-fA-F]{2})\b",clean)
            if not vals:continue
            raw=bytes(int(v,16) for v in vals)
            if len(raw)==W*H*p and sha(raw)==expected:candidates.append(raw)
        assert len(candidates)==1,(name,len(candidates))
        raw=candidates[0];packed=encode(raw,p)
        assert len(packed)<len(raw)
        # Preserve descriptor names; RAW formats prevent built-in uncompressed fallback.
        target="LV_IMG_CF_RAW_ALPHA" if p==3 else "LV_IMG_CF_RAW_CHROMA_KEYED"
        (host/(name+"_raw.c")).write_text(emit(name+"_raw",cf,raw))
        path.write_text(emit(name,target,packed))
        (host/(name+"_packed.c")).write_text(emit(name,target,packed))
        rawtotal+=len(raw);packedtotal+=len(packed)
        print(f"R07_ENCODE {name} raw={len(raw)} packed={len(packed)} raw_sha256={sha(raw)} packed_sha256={sha(packed)}")
    print(f"R07_ENCODE_TOTAL raw={rawtotal} packed={packedtotal} gross_saved={rawtotal-packedtotal}")
if __name__=="__main__":main()
