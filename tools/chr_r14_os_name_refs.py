#!/usr/bin/env python3
"""Metadata-only, exact-archive static name-reference experiment. No vendor execution."""
import argparse, json
from collections import Counter
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from chr_r08_kaico_cfg import walk, tests
from chr_r07_kaico_static import ARCHIVE_SHA, OS_SHA

def gitblob(data):
    return sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def locations(data, marker):
    return [i for i in range(len(data)) if data.startswith(marker, i)]

def counts(data, lens, marker, root=0x100, header=True):
    locs = locations(data, marker)
    seen, conflicts, _, _ = walk(data, lens, root=root, header=header)
    direct = Counter()
    interior = Counter()
    marked = {p for a,n in seen.items() for p in range(a,a+n)}
    for a,n in seen.items():
        if a in conflicts or n != 3 or data[a] not in (0x01,0x11,0x21): continue
        ptr=int.from_bytes(data[a+1:a+3], "little")
        k={0x01:"BC",0x11:"DE",0x21:"HL"}[data[a]]
        if ptr in locs: direct[k]+=1
        elif any(i < ptr < i+len(marker) for i in locs): interior[k]+=1
    return {"occurrences":len(locs),"start_pointer_loads":sum(direct.values()),
            "interior_pointer_loads":sum(interior.values()),
            "marker_bytes_in_walk":sum(p in marked for i in locs for p in range(i,i+len(marker))),
            "walk_starts":len(seen),"conflicting_starts":len(conflicts)}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("archive",type=Path);p.add_argument("opcodes",type=Path)
    p.add_argument("--owner-names-json",type=Path,help="optional private list of owner save filenames, do not publish")
    a=p.parse_args()
    assert gitblob(Path(__file__).with_name("chr_r08_kaico_cfg.py").read_bytes())=="292aad53a7954515574c2e275bad255635232e5c"
    assert gitblob(Path(__file__).with_name("chr_r07_kaico_static.py").read_bytes())=="34561e56565d34c5cb30721948e26c228b38bdbe"
    raw=a.opcodes.read_bytes()
    assert gitblob(raw)=="6d5e4f309252ce6fa6b0716738ffdd5a1501747d"
    table=json.loads(raw)["unprefixed"]
    lens=[table[f"0x{i:02X}"]["bytes"] for i in range(256)]; lens[0xcb]=2
    tests(lens)
    # Synthetic ROM, one reachable pointer to name and one unreachable pointer.
    f=bytearray(64);f[:4]=b"\x21\x20\x00\xc9";f[4:7]=b"\x11\x20\x00"
    f[32:42]=b"GBOS    GB"
    c=counts(f,lens,b"GBOS    GB",root=0,header=False)
    assert c["occurrences"]==1 and c["start_pointer_loads"]==1 and c["interior_pointer_loads"]==0 and c["marker_bytes_in_walk"]==0
    f[:4]=b"\x21\x21\x00\xc9"
    c=counts(f,lens,b"GBOS    GB",root=0,header=False)
    assert c["start_pointer_loads"]==0 and c["interior_pointer_loads"]==1
    print("R14_NAME_REFERENCE_SELFTEST_PASS 2 fixture cases")
    assert a.archive.stat().st_size==25753
    archive=a.archive.read_bytes(); assert len(archive)==25753 and sha256(archive).hexdigest()==ARCHIVE_SHA
    with ZipFile(BytesIO(archive)) as z:
        i=z.getinfo("EDGB/GBOS.GB"); assert i.file_size==32768
        data=z.read(i); assert sha256(data).hexdigest()==OS_SHA
        s=[i for i in z.infolist() if i.filename.startswith("EDGB/SAVE/") and not i.is_dir()]
        owner=None
        if a.owner_names_json:
            assert a.owner_names_json.stat().st_size<=4096
            raw_names=a.owner_names_json.read_bytes(); assert len(raw_names)<=4096
            names=json.loads(raw_names); assert isinstance(names,list) and len(names)<=128 and all(isinstance(n,str) and n and "/" not in n and "\\" not in n for n in names)
            owner=set(names)
        print("R14_ARCHIVE_GATE_PASS",len(archive),ARCHIVE_SHA)
        print("R14_OS_GATE_PASS",len(data),OS_SHA,"ZIP_DATE",i.date_time)
        print("R14_SAVE_METADATA",len(s),"SIZE32K",sum(i.file_size==32768 for i in s),"DATE_20161216",sum(i.date_time[:3]==(2016,12,16) for i in s),"OWNER_FILENAME_INTERSECTION",len({Path(i.filename).name for i in s}&owner) if owner is not None else "not supplied")
        note_entry=z.getinfo("EDGB/READ AND THEN DELETE.txt"); assert note_entry.file_size==148
        note=z.read(note_entry)
        print("R14_SETUP_NOTE_SHA256",sha256(note).hexdigest(),"EDGB_ROOT_INSTRUCTIONS",b"Extract the EDGB folder" in note and b"root of your Micro SD" in note)
    print("R14_HEADER",f"CGB={data[0x143]:02X} TYPE={data[0x147]:02X} ROM_SIZE={data[0x148]:02X} RAM_SIZE={data[0x149]:02X} VERSION={data[0x14c]:02X}",f"HEADER_VALID={data[0x14d]==(-sum(data[0x134:0x14d])-25)&255}",f"GLOBAL_STORED={int.from_bytes(data[0x14e:0x150],'big'):04X} GLOBAL_COMPUTED={(sum(data[:0x14e])+sum(data[0x150:]))&65535:04X}")
    for name,marker in [("gbos_prefix",b"GBOS"),("gbos_padded_prefix",b"GBOS    GB"),("gbos_full_83",b"GBOS    GB "),("gbos_dot",b"GBOS.GB"),("edgb",b"EDGB"),("auth_error_marker",b"Authentication error")]:
        print("R14_STATIC_LITERAL",name,json.dumps(counts(data,lens,marker),sort_keys=True))
    print("R14_STATIC_PASS_NO_BOOT_CONTRACT_NO_DEVICE_IO")
if __name__=="__main__":main()
