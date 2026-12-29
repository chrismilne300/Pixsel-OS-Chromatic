#!/usr/bin/env python3
"""Compile only byte-validation functions from pinned Magic Trick source.
No upstream code is copied into this project artifact. No MCU nor FPGA I/O.
Requires GCC, Python 3, original pinned cart_bulk.c.
"""
import argparse, ctypes, hashlib, re, struct, subprocess, tempfile, unittest, zlib
from pathlib import Path

BLOB = "750de0021ed06955f024bdeb113867832241decf"
SEQ = 53
SIZE = 1036
# Exact functions Crc32Byte, BlockCrc32, ReadLittleEndian32,
# ValidateVirtualQspiResponse and ValidateQspiResponse are retained at run time.
# Fixed constants are checked against upstream h and c source provenance below.
HDR_BLOB = "2feef686aec26ea6f39d25ba880142be9de36eec"
def verify(p, expected):
    b = p.read_bytes()
    got = hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
    if got != expected:
        raise ValueError(f"source does not match pinned Git blob: {p} ({got})")
    print(f"verified {p.name} {got}",flush=True)
    return b.decode("utf-8")

def compile_library(root, tmp):
    text=verify(root/"mcu/main/cart_bulk.c",BLOB)
    hdr=verify(root/"mcu/main/cart_bulk.h",HDR_BLOB)
    consts = {}
    for name, value, source in (
        ("kCartBulkProtocol",1,text),("kCartBulkStatusReady",1,text),
        ("kCartBulkBlockSize",1024,hdr),("kCartBulkMetadataSize",12,hdr)):
        if not re.search(r"\b"+name+r"\s*=\s*"+str(value)+r"\b",source):
            raise ValueError("unexpected upstream constant "+name)
        consts[name]=value
    lines=text.splitlines(keepends=True)
    crc_fn="".join(lines[75:84])
    functions="".join(lines[85:107])+"".join(lines[209:244])
    for fn in ("Crc32Byte","BlockCrc32","ReadLittleEndian32","ValidateVirtualQspiResponse","ValidateQspiResponse"):
        if fn not in crc_fn+functions:raise ValueError("missing exact extracted code")
    c_file=Path(tmp)/"cart_validate_extract.c"
    lib=Path(tmp)/"cart_validate_extract.so"
    constants="enum {"+", ".join(f"{k}={v}" for k,v in consts.items())+"};\n"
    c_file.write_text("""#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
typedef int esp_err_t;
enum {ESP_OK=0,ESP_ERR_INVALID_RESPONSE=1,ESP_ERR_INVALID_CRC=2};
"""+constants+crc_fn+"""
/* Host shim using upstream CRC byte implementation, chained reflected CRC32
 * with complement on entry and exit. Not ESP hardware unit or driver. */
static uint32_t esp_rom_crc32_le(uint32_t seed,const uint8_t *p,size_t n){
    seed=~seed;
    while(n--)seed=Crc32Byte(seed,*p++);
    return ~seed;
}
static uint8_t QspiResponse[kCartBulkMetadataSize+kCartBulkBlockSize];
"""+functions+"""
/* Explicit host test boundary checks array length before passing to upstream. */
int validate(const uint8_t *data,size_t len,uint8_t seq,bool has_expected,uint32_t expected){
    if(len!=sizeof(QspiResponse))return 3;
    memcpy(QspiResponse,data,len);
    return ValidateQspiResponse(seq,has_expected,expected);
}
int validate_virtual(const uint8_t *data,size_t len,uint16_t seq){
    if(len!=sizeof(QspiResponse))return 3;
    memcpy(QspiResponse,data,len);
    return ValidateVirtualQspiResponse(seq);
}
""")
    subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIC","-shared",str(c_file),"-o",str(lib)],check=True)
    print("compiled exact pinned C validation functions with isolated host shim",flush=True)
    v=ctypes.CDLL(str(lib))
    v.validate.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_uint8,ctypes.c_bool,ctypes.c_uint32]
    v.validate.restype=ctypes.c_int
    v.validate_virtual.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_uint16]
    v.validate_virtual.restype=ctypes.c_int
    return v

def mkframe(seq=SEQ):
    h=bytes((ord("C"),ord("B"),1,1,seq&255,seq>>8,0,4))
    p=bytes((i*73+19)&255 for i in range(1024))
    c=zlib.crc32(bytes(h[i] for i in (3,4,6,7))+p)&0xffffffff
    return h+struct.pack("<I",c)+p,c

def perturb(frame,i):
    f=bytearray(frame);f[i]^=1;return bytes(f)

class Cases(unittest.TestCase):
    def chk(self,b, expected=0, seq=SEQ, enforce=False, result=0):
        self.assertEqual(LIB.validate(b,len(b),seq,enforce,expected),result)
    def test_valid(self):
        f,c=mkframe();self.chk(f)
    def test_expected_crc(self):
        f,c=mkframe();self.chk(f,c,enforce=True)
    def test_wrong_expected_crc(self):
        f,c=mkframe();self.chk(f,c^1,enforce=True,result=2)
    def test_wrong_magic_version_status(self):
        f,_=mkframe()
        for i in (0,1,2,3):
            with self.subTest(i=i):self.chk(perturb(f,i),result=1)
    def test_wrong_sequence(self):
        f,_=mkframe();self.chk(f,seq=SEQ+1,result=1)
    def test_wrong_seq_high(self):
        f,_=mkframe();self.chk(perturb(f,5),result=1)
    def test_wrong_length_field(self):
        f,_=mkframe()
        for i in (6,7):self.chk(perturb(f,i),result=1)
    def test_truncated_or_padded(self):
        f,_=mkframe();self.chk(f[:-1],result=3);self.chk(f+b"x",result=3)
    def test_corrupt_crc_field(self):
        f,_=mkframe();self.chk(perturb(f,8),result=2)
    def test_corrupt_payload_first_and_last(self):
        f,_=mkframe()
        for i in (12,len(f)-1):self.chk(perturb(f,i),result=2)
    def test_virtual_metadata_only(self):
        f,_=mkframe(seq=0x1122)
        self.assertEqual(LIB.validate_virtual(f,len(f),0x1122),0)
        self.assertEqual(LIB.validate_virtual(perturb(f,12),len(f),0x1122),0)
        self.assertEqual(LIB.validate_virtual(f,len(f),0x1123),1)
    def test_coherent_old_frame_remains_valid_no_media_identity(self):
        # Demonstrates why the upstream 8-bit validator alone is insufficient
        # for a sector protocol where sequence repeats or media changes.
        f,_=mkframe()
        self.chk(f)
        self.chk(f)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source_root",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="r43-qspi-") as tmp:
        LIB=compile_library(args.source_root,tmp)
        unittest.main(argv=[__file__],verbosity=2)
