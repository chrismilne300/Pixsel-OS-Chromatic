#!/usr/bin/env python3
"""Host-only Petit FatFs nested ROM catalogue; synthetic metadata sectors only.

Builds no ROM/firmware, cannot open live media. Reuses R02 sector verifier and
R06 FAT32 root model; requires pinned text-only sources from R11.
"""
import hashlib
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"diagnostics"))
from chr_r06_fat32_model import (FixtureMedia, make_volume, root_list, START,
                                 RESERVED, FAT, TOTAL)
from chr_r02_sector_model import ReadFault

PINNED = {
    "src/pff.c": "c581a5bdeee88d790c5b26ec79ac6b88b3dc39f5",
    "include/pff.h": "78e9e50cc34730cf13a52c9f6503fae042fb7709",
    "include/pffconf.h": "2146c201173afe7cba8cb82a4ac3193419e6daca",
    "include/diskio.h": "a1430d17b7ce0d158a9b8b205c633b4d823e4825",
    "LICENSE": "0570f8ba54384ba8ac0bd798c4f65a9c5c50f238",
}
INHERITED = {
    "chr_r02_sector_model.py":"ea4de4badaa48390fcdde8d0c12b0c7e4566dfaf8a29eb1e3bbdc862cd13459d",
    "chr_r06_fat32_model.py":"739a9025a12b897c7646aec5e3c1696e43ec8cf09d763ace401689e0e039c806",
}
def verify_pins():
    for name,val in INHERITED.items():
        assert hashlib.sha256((ROOT/"diagnostics"/name).read_bytes()).hexdigest()==val
    for name,val in PINNED.items():
        raw=(ROOT/"upstream"/"txt"/name).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==val
        print("PIN",name,val)
def entry(name, attr, cluster, size=0, fat32=False):
    assert len(name)==11
    row=bytearray(32)
    row[:11]=name
    row[11]=attr
    struct.pack_into("<H",row,26,cluster&0xffff)
    if fat32: struct.pack_into("<H",row,20,cluster>>16)
    struct.pack_into("<I",row,28,size)
    return bytes(row)
def sector(rows, filler=bytes(32)):
    assert len(rows)<=16
    return b"".join(rows+[filler]*(16-len(rows)))
def make(kind,mbr,cycle=False):
    # FAT32 base from unchanged R06; complete replacement of synthetic directory
    # metadata; FAT16 is a small invented geometry fixture, not parser code.
    start=START if mbr else 0
    is32=kind==32
    if is32:
        cap,s=make_volume(mbr)
        boot=bytearray(s[start]);boot[82:90]=b"FAT32   ";s[start]=bytes(boot)
        fat1=start+RESERVED; fat2=fat1+FAT;data=fat2+FAT;root=data
        root_cl=2
        dirs=(3,4,5,7)
        fatsz=FAT
    else:
        reserved,fatsz,root_sectors,clusters=1,33,2,8192
        total=reserved+fatsz*2+root_sectors+clusters
        cap=start+total
        boot=bytearray(512);boot[:3]=b"\xeb\x3c\x90";boot[-2:]=b"\x55\xaa"
        struct.pack_into("<H",boot,11,512);boot[13]=1
        struct.pack_into("<H",boot,14,reserved);boot[16]=2
        struct.pack_into("<H",boot,17,32)
        struct.pack_into("<H",boot,19,total);boot[21]=0xf8
        struct.pack_into("<H",boot,22,fatsz)
        struct.pack_into("<I",boot,28,start);boot[54:62]=b"FAT16   "
        s={start:bytes(boot)}
        if mbr:
            table=bytearray(512);table[-2:]=b"\x55\xaa";table[450]=0x06
            struct.pack_into("<II",table,454,start,total);s[0]=bytes(table)
        fat1=start+reserved;fat2=fat1+fatsz;root=fat2+fatsz
        data=root+root_sectors;root_cl=0
        dirs=(2,3,4,6)
        s[root+1]=bytes(512)
    gb,gbc,nested,gb_end=dirs
    fat=bytearray(512)
    values={0:0xffffff8 if is32 else 0xfff8,1:0xfffffff if is32 else 0xffff,
            gb:gb if cycle else gb_end,gbc:0xfffffff if is32 else 0xffff,
            nested:0xfffffff if is32 else 0xffff,
            gb_end:0xfffffff if is32 else 0xffff}
    if is32: values[2]=0xfffffff
    # Payload data never exposed at this boundary. Allocate metadata-only file
    # references; PFF readdir must never open these clusters.
    for cl in range(40,48):values[cl]=0xfffffff if is32 else 0xffff
    for cl,v in values.items():struct.pack_into("<I" if is32 else "<H",fat,cl*(4 if is32 else 2),v)
    s[fat1]=s[fat2]=bytes(fat)
    def e(n,a,c,z=0):return entry(n,a,c,z,is32)
    lfn=bytes([0x41])+bytes(10)+b"\x0f"+bytes(20)
    dead=bytes([0xe5])+bytes(31)
    s[root]=sector([
        e(b"VOLUME     ",8,0),lfn,dead,
        e(b"PXR15A  GB ",0x20,40,32768),
        e(b"OTHER   GBC",0x20,41,65536),
        e(b"SAVE    SAV",0x20,42,8192),
        e(b"ZERO    GB ",0x20,0,0),
        e(b"HIDDEN  GB ",0x22,43,32768),
        e(b"GB         ",0x10,gb),e(b"GBC        ",0x10,gbc)])
    def d(c):return data+c-2
    s[d(gb)]=sector([e(b".          ",0x10,gb),e(b"..         ",0x10,root_cl),
                     e(b"NESTED     ",0x10,nested)]+[dead]*13)
    s[d(gb_end)]=sector([e(b"DEMO    GB ",0x20,44,32768),
                         e(b"LONGNA~1GBC",0x20,45,65536)])
    s[d(gbc)]=sector([e(b".          ",0x10,gbc),e(b"..         ",0x10,root_cl),
                      e(b"COLOUR  GBC",0x20,46,32768)])
    s[d(nested)]=sector([e(b".          ",0x10,nested),e(b"..         ",0x10,gb),
                         e(b"TEST2   GB ",0x20,47,32768)])
    # Fixture directory-only allowlist, not media mount validity certification.
    meta={"fat1":fat1,"fat2":fat2,"root":root,"fault_lba":d(gbc),
          "data":data,"dir_ids":dirs,"root_cl":root_cl,"fatsz":fatsz}
    return cap,s,meta
def verify_fixture(cap,s,meta,is32,mbr,second=None):
    media=FixtureMedia(cap,s,second)
    # Reuse pair validation over explicitly approved metadata sectors ONLY.
    snap={lba:media.pair(lba) for lba in sorted(s)}
    if snap[meta["fat1"]]!=snap[meta["fat2"]]:
        raise ReadFault("fixture FAT mirror disagreement")
    if is32:
        root=root_list(FixtureMedia(cap,s),"mbr" if mbr else "superfloppy")
        assert {r.alias for r in root if r.directory}=={"GB","GBC"}
    return snap,len(media.reads)
def init(b): return "{"+",".join(str(x) for x in b)+"}"
def fixtures(path):
    lines=["/* In-memory fixture metadata only; file-payload sectors absent. */",
           "struct fixture_sector { uint32_t lba; uint8_t bytes[512]; };",
           "struct fixture_case { const char *name; uint32_t capacity; unsigned type; const struct fixture_sector *sectors; unsigned count; uint32_t fault_lba; unsigned cycle; };"]
    names=[]
    for fmt in (16,32):
        for mbr in (False,True):
            for cycle in (False,True) if fmt==32 and mbr else (False,):
                name=f"fat{fmt}_{'mbr' if mbr else 'sfd'}"+("_cycle" if cycle else "")
                cap,s,meta=make(fmt,mbr,cycle)
                snap,n=verify_fixture(cap,s,meta,fmt==32,mbr)
                if not cycle:
                    try:verify_fixture(cap,s,meta,fmt==32,mbr,{meta["root"]:bytes(512)})
                    except ReadFault:print("PAIR_DRIFT_REJECT",name)
                    else:raise AssertionError("pair mismatch accepted")
                    a=dict(s);bad=bytearray(a[meta["fat2"]]);bad[9]^=1;a[meta["fat2"]]=bytes(bad)
                    try:verify_fixture(cap,a,meta,fmt==32,mbr)
                    except ReadFault:print("MIRROR_REJECT",name)
                    else:raise AssertionError("mirror mismatch accepted")
                lines += [f"static const struct fixture_sector {name}[] = {{"]
                for lba,b in snap.items():lines.append(f"{{{lba}u,{init(b)}}},")
                lines.append("};")
                names.append(f'{{"{name}",{cap}u,{fmt}u,{name},{n}u,{meta["fault_lba"]}u,{int(cycle)}u}}')
                print("FIXTURE_PAIR_PASS",name,"paired_metadata_sectors",n,
                      "capacity",cap,"metadata_sha256",hashlib.sha256(b"".join(struct.pack("<I",k)+v for k,v in snap.items())).hexdigest())
    lines += ["static const struct fixture_case cases[] = {",",\n".join(names),"};"]
    path.write_text("\n".join(lines)+"\n")
def main():
    verify_pins()
    with tempfile.TemporaryDirectory(prefix="chr_r16_pff_") as tmp:
        p=pathlib.Path(tmp);shutil.copytree(ROOT/"upstream"/"txt",p/"txt")
        # Exact pinned config with one intentional change: enable FAT16.
        conf=p/"txt"/"include"/"pffconf.h"
        raw=conf.read_bytes(); assert raw.count(b"#define PF_FS_FAT16     0")==1
        conf.write_bytes(raw.replace(b"#define PF_FS_FAT16     0",b"#define PF_FS_FAT16     1"))
        print("CONFIG_SHA256",hashlib.sha256(conf.read_bytes()).hexdigest())
        (p/"gbdk").mkdir();(p/"gbdk"/"platform.h").write_text("#define BANKED\n")
        fixtures(p/"r16_fixture.h")
        exe=p/"r16_test"
        subprocess.run(["gcc","-std=c99","-O1","-g","-Wall","-Wextra",
                        "-Wno-unknown-pragmas","-fsanitize=address,undefined",
                        "-fno-omit-frame-pointer","-fno-pie","-no-pie",
                        "-I",str(p),"-I",str(p/"txt"/"include"),
                        str(ROOT/"r16_catalogue_host.c"),str(p/"txt"/"src"/"pff.c"),
                        "-o",str(exe)],check=True)
        syms=subprocess.check_output(["nm",str(exe)],text=True)
        assert not re.search(r"(?m)\b(?:pf_write|disk_writep)$",syms)
        print("WRITE_API_NOT_LINKED",flush=True)
        subprocess.run([str(exe)],check=True,env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0:halt_on_error=1","UBSAN_OPTIONS":"halt_on_error=1"})
    print("CHR_R16_PFF_NESTED_PASS")
if __name__=="__main__":main()
