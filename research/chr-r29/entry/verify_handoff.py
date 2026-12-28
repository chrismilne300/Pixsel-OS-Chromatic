"""Offline-only static corroboration of prior physical WRAM receipt.
No device IO; the supplied files are ordinary local inputs. Do not execute the C export.
Only writes the metadata receipt to stdout.
"""
import argparse,hashlib,json,pathlib,re,zipfile,zlib
H=lambda b:hashlib.sha256(b).hexdigest()
def crc(b):return f"{zlib.crc32(b):08X}"
p=argparse.ArgumentParser()
p.add_argument("archive",type=pathlib.Path);p.add_argument("capture",type=pathlib.Path);p.add_argument("export",type=pathlib.Path)
x=p.parse_args()
a=x.archive.read_bytes();b=x.capture.read_bytes();c=x.export.read_bytes()
assert H(a)=="c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455"
with zipfile.ZipFile(x.archive) as z: r=z.read("EDGB/GBOS.GB")
assert H(r)=="a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae"
assert H(b)=="2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd"
assert len(b)==len(r)==32768
s=c.decode('ascii')
src=0x5d1;refsrc=0x5c6
# Verify the native copy instruction operand, destination, 8-bit zero count,
# increment/decrement loop and jump to copied WRAM; corroborate C translations.
assert H(b[0x5c0:0x5d1])=="9833e3dbbb51e0cc738269c533000b8d940b27cf94e822b9ea09cd3eb0a03ad3"
# The generated C is a second textual view, not an independent read.
features=[
 "/* 05c0 */     ctx->hl = 0x05d1;",
 "/* 05c3 */     ctx->de = GB_WRAM0_BASE;",
 "/* 05c6 */     ctx->b = 0x00;",
 "/* 05c8 */     ctx->a = gbrt_timed_hl_read_auto(ctx, 1);",
 "/* 05c9 */     gb_tick(ctx, 7);",
 "/* 05ca */     gbrt_timed_inc16(ctx, &ctx->de);",
 "/* 05cb */     ctx->b = gb_dec8(ctx, ctx->b);",
 "/* 05cc */     if (!ctx->f_z) {",
 "/* 05ce */     gbrt_timed_jump(ctx, 0xc000, 16); return;"
]
assert all(s.count(f)==1 for f in features)
w=b[src:src+256];v=r[refsrc:refsrc+256]
diff=[{"offset":i,"prior":old,"captured":new} for i,(old,new) in enumerate(zip(v,w)) if old!=new]
assert diff==[{"offset":20,"prior":0xdf,"captured":0xea}]
got=(crc(w),crc(w[:16])); ref=(crc(v),crc(v[:16]))
assert got==("597D9828","3DE6E51B") and ref==("EE9F73DB","3DE6E51B")
rep={"scope":"offline metadata only; no physical device use",
 "input":{"owner_archive_sha256":H(a),"reference_image_sha256":H(r),"capture_sha256":H(b),"generated_export_sha256":H(c),"capture_bytes":len(b)},
 "prior_photo":{"report":"dev/chr-r18 docs/CHR-R18_R17P_PHYSICAL_RECEIPT.md","blob_sha":"469fa54453bce0e6dae7455157418147c250bab2","full_crc32":got[0],"prefix_crc32":got[1]},
 "reference":{"copy_origin":f"{refsrc:04X}","wrambase":"C000","bytes":256,"full_crc32":ref[0],"prefix_crc32":ref[1]},
 "capture":{"copy_origin":f"{src:04X}","wrambase":"C000","bytes":256,"full_crc32":got[0],"prefix_crc32":got[1],"diff_count":len(diff),"only_offset":diff[0]["offset"],"generated_copy_features_pass":len(features),"full_copy_matches_photo":True},
 "limits":["CRC comparison is not cryptographic identity","single failed-integrity capture; no repeat acquisition","C generated from the same capture is not independent evidence","entry mapping and safety, SD-visible post-handoff, flash decode, and recovery remain unproven"]}
print(json.dumps(rep,indent=2))
