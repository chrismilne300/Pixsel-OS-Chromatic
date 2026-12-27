#!/usr/bin/env python3
"""Run unchanged pinned upstream Petit FatFs against existing R09 fixtures on host.

Downloads selected *source text only* by immutable revision/blob; no ROMs,
hardware API, file transfer, live media, USB/serial or mapper commands.
All generated fixtures and compiled binaries live in an auto-deleted tempdir.
"""
from pathlib import Path
import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "diagnostics"))
from chr_r09_file_digest import source_fixture, ORIGINAL, EXPECTED_SHA, verify_test_file
from chr_r06_fat32_model import START, SECTOR, FixtureMedia, modify

REPOS = {
    "txt": ("RodrigoCard/TXTReaderGB", "b473b93aa8e83988a23dc35e83aa2093d51cf00b"),
    "vgm": ("untoxa/VGM_player", "d2c30b2cce92fdbeaf2dba5d71d92f8633c505ff"),
}
# Git blob SHA-1s recovered for these exact revisions; LF normalization is only
# for equality comparison, not for compiling; verified bytes are untouched.
MANIFEST = {
    "txt": {
        "LICENSE": "0570f8ba54384ba8ac0bd798c4f65a9c5c50f238",
        "README.md": "9012e5f7aed4a0e8fce6b40afbe803ca70cc94db",
        "Makefile": "66b5bbc92da5b4698b1568959e24313298a1af4a",
        "Makefile.targets": "0589eb69f6f265badf4498ede32aa903bfeea140",
        "include/diskio.h": "a1430d17b7ce0d158a9b8b205c633b4d823e4825",
        "include/pff.h": "78e9e50cc34730cf13a52c9f6503fae042fb7709",
        "include/pffconf.h": "2146c201173afe7cba8cb82a4ac3193419e6daca",
        "src/pff.c": "c581a5bdeee88d790c5b26ec79ac6b88b3dc39f5",
        "include/gb/everdrivex/everdrivex.h": "9dbf2e5e04a358b5eb39a85fdd223a4603b1f5e0",
        "include/gb/everdrivex/spi.h": "f9ac5dda32e99d7fee1a72701ab81ee94199e30b",
        "src/gb/everdrivex/diskio.c": "66f6cf8b989c805ce62aa7c29230258c4d42e884",
        "src/gb/everdrivex/spi.c": "c4c1b910e6a1cf5c981ec38586e4d206570a088d",
        "include/gb/ezflashjr/ezflashjr.h": "e3c76e2b8ef1bc529ae9423b296292cf79c9fc3d",
        "src/gb/ezflashjr/diskio.c": "27496c695604535811ab7da30cdb4f964559f30d",
        "src/filebrowser.c": "2335282c00cda6a42e17ceeb91fde33cf07054cb",
        "src/main.c": "2383c89340ec9915183131bd9cfa8b0fa7ef2f76",
        "src/globals.c": "acb98dfc3d3f49520d546c0d0c2a741ba26db8c9",
        "src/bankdata.c": "d80537bb57874054126b0114ca01690d1ce0f295",
        "src/txt_player.c": "ba1e6b873eda3f43d01db0220959f21988cf3a00",
        "include/txt_player.h": "037c6d404858bd52ff1a4cb7a279b582d16c3651",
        "src/pff_stub.c": "339fa6a40ab979c79edd2d73bb895768217b0339",
        "include/pff_stub.h": "e8ae881c93275811c8a7e8f896fbcd670dfb20f5",
    },
    "vgm": {
        "LICENSE": "7f784f74cc5445bf2329acbffe36701c7fafc9e4",
        "README.md": "7f99ba6ff4986eb5e6679991b4dcf170ec71848f",
        "Makefile": "e63541a9ebbf9e54d63941804b27d806f2554efd",
        "Makefile.targets": "a405357024eb89e368af96a9662a339a0d26bce8",
        "include/diskio.h": "9590c98847d599a8d5b52fce0dfa9331c119a895",
        "include/pff.h": "fc64eb9106a01850ee51539d30e4bd6227e5edd0",
        "include/pffconf.h": "569138896fe87d929eb4f8d35f8ec1be201f69f6",
        "src/pff.c": "fbe6c3791db90730ae21e52cecaf73a72df16f46",
        "include/gb/everdrivex/everdrivex.h": "f61b23a7b3b569237e3ef3588d74bbd32ceb32f4",
        "include/gb/everdrivex/spi.h": "f9ecaf7f8a47c35603886fdaa453783d888cee7e",
        "src/gb/everdrivex/diskio.c": "9bebdc173c953fc6964418a775b402cb0c93ed52",
        "src/gb/everdrivex/spi.c": "5c6afd97e889bb8e78e28c69488590604b2074fc",
        "include/gb/ezflashjr/ezflashjr.h": "fbc7d64a4ecc227cd3a4a98aa97e8564e9c766be",
        "src/gb/ezflashjr/diskio.c": "2af7712e81d4fdc62f73027223ed7bcf1950cc1d",
        "src/filebrowser.c": "2a93c4086dc3966d504e63f8183a2071467e17b3",
        "src/main.c": "c8eb6078a83c2db6364aa52853b56dd278130539",
        "src/globals.c": "aa17818dced9a8fc74787636bdf9e9bef7ea5a33",
        "src/bankdata.c": "3be8e99f5d7fe306da72e2fc09dfaf009e7a8d0e",
        "src/gb/vgm_player.c": "fa2cc49c88705759c749d5036f44433a821bcdaf",
        "include/vgm_player.h": "73292ce1c185df1c0e44167c75ed269f8b4fb075",
        "src/buffers.s": "38531f2a7d4ef48c36454196d19f53d861e408b3",
    },
}
CORE = (
    "src/pff.c", "include/pff.h", "include/pffconf.h", "include/diskio.h",
    "src/gb/everdrivex/diskio.c", "src/gb/everdrivex/spi.c",
    "include/gb/everdrivex/everdrivex.h", "include/gb/everdrivex/spi.h",
    "src/gb/ezflashjr/diskio.c", "include/gb/ezflashjr/ezflashjr.h",
)

def blob_sha(b):
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()

def load_sources(target, local):
    for key, (repo, rev) in REPOS.items():
        for filename, expected in MANIFEST[key].items():
            if local:
                b = (local / key / filename).read_bytes()
            else:
                url = f"https://raw.githubusercontent.com/{repo}/{rev}/{filename}"
                result = subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "30", url],
                                        check=True, capture_output=True)
                b = result.stdout
            if len(b) > 128*1024 or blob_sha(b) != expected:
                raise ValueError(f"source mismatch: {repo} {rev} {filename}")
            # No binary/ROM fetched. Require source decodable as UTF-8.
            b.decode("utf-8")
            dest = target / key / filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b)
            print(f"SOURCE_BLOB {key} {filename} {expected} {len(b)}")
    for filename in CORE:
        a,b = [(target/key/filename).read_text(encoding="utf-8") for key in REPOS]
        if a != b:
            raise ValueError(f"normalized source divergence: {filename}")
        print(f"LF_IDENTICAL {filename} sha256={hashlib.sha256(a.encode()).hexdigest()}")

def initializer(b):
    return "{" + ",".join(str(x) for x in b) + "}"

def fixtures(path):
    # Reuse R09 fixture + software verifier. R09/R06 didn't need FAT32 type
    # string at BPB offset 82; upstream PFF check_fs needs it.
    binary = bytes((37*i+11) % 256 for i in range(len(ORIGINAL)))
    lines = [
        "struct fixture_sector { uint32_t lba; uint8_t bytes[512]; };",
        f"static const uint8_t original[] = {initializer(ORIGINAL)};",
        f"static const uint8_t binary[] = {initializer(binary)};"
    ]
    for mbr, tag, payload in [(True,"mbr_text",ORIGINAL),(False,"sfd_binary",binary)]:
        cap,s,root=source_fixture(mbr)
        # R09's hardened verifier accepts only fixed text alias, so first
        # verify untouched original fixture, then generate a binary variant.
        receipt=verify_test_file(FixtureMedia(cap,s), "mbr" if mbr else "superfloppy", EXPECTED_SHA)
        assert receipt.bytes_read == 1103 and receipt.clusters==3
        modify(s,START if mbr else 0,82,b"FAT32   ")
        if not mbr:
            modify(s,root,0,b"PIXSEL  BIN")
            for i,cl in enumerate((3,7,5)):
                part=payload[i*SECTOR:(i+1)*SECTOR]
                s[root+cl-2]=part+b"\xa5"*(SECTOR-len(part))
        prefix=tag.split("_")[0].upper()
        lines += [f"#define {prefix}_CAPACITY {cap}u",f"#define {prefix}_FAILURE_LBA {root+5}u",
                  f"static const struct fixture_sector {tag}[] = {{"]
        lines += [f"{{{lba}u,{initializer(bytes(b))}}}," for lba,b in sorted(s.items())]
        lines += ["};"]
        print(f"SYNTHETIC_FIXTURE {tag} sectors={len(s)} bytes={len(payload)} chain=3,7,5 sha256={hashlib.sha256(payload).hexdigest()}")
    path.write_text("\n".join(lines)+"\n")

def run(target):
    (target/"gbdk").mkdir()
    (target/"gbdk"/"platform.h").write_text("/* Host ABI shim: no cartridge definitions. */\n#define BANKED\n")
    fixtures(target / "chr_r11_fixture.h")
    for key in REPOS:
        exe=target/key/"pff_fixture_test"
        cmd=["gcc","-std=c99","-O1","-g","-Wall","-Wextra","-Wno-unknown-pragmas",
             "-fsanitize=address,undefined","-fno-omit-frame-pointer","-fno-pie","-no-pie",
             "-I",str(target),"-I",str(target/key/"include"),str(BASE/"chr_r11_pff_host_test.c"),
             str(target/key/"src/pff.c"),"-o",str(exe)]
        subprocess.run(cmd,check=True)
        nm = subprocess.check_output(["nm",str(exe)], text=True)
        if re.search(r"(?m)^.*\b(?:pf_write|disk_writep)$",nm):
            raise RuntimeError("write API unexpectedly linked")
        print(f"HOST_TEST {key} write_symbols_absent=1",flush=True)
        subprocess.run([str(exe)],check=True,env={**os.environ, "ASAN_OPTIONS": "detect_leaks=0:halt_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1"})
    print("CHR_R11_PFF_REUSE_PASS")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--local-verified-sources",type=Path,
                        help="Optional directory holding selected upstream source text; still blob-verified")
    a=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="chr_r11_pff_") as d:
        p=Path(d)
        load_sources(p,a.local_verified_sources)
        run(p)
if __name__=="__main__":
    main()
