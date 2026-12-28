#!/usr/bin/env python3
"""Read-only owner capture audit. Mutates an in-memory copy, emits JSON only.
No ROM file output; no cartridge access or boot authorization.
"""
from pathlib import Path
import hashlib,json,sys,zipfile

capture=Path(sys.argv[1]).read_bytes()
archive=zipfile.ZipFile(sys.argv[2]).read('EDGB/GBOS.GB')
sha=lambda b:hashlib.sha256(b).hexdigest()
assert len(capture)==len(archive)==0x8000
assert sha(capture)=='2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd'
assert sha(archive)=='a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae'
# Stock browser call sites, verified against immutable input.
calls={0x0900:0x1892,0x091b:0x6d6f,0x0c2d:0x1d0b,0x6f26:0x1d0b,
       0x6e00:0x6781,0x6f61:0x6924,0x6f8c:0x6924,0x6fb2:0x6924,0x6fea:0x6924,
       0x4fa9:0x7035}
for address,dest in calls.items():
    assert capture[address:address+3]==b'\xcd'+dest.to_bytes(2,'little'), (hex(address),hex(dest))
# Verify stock count clear, count increment and exit, locator index and size.
assert sha(capture[0x189d:0x18a4])=='e5a879c33b2173a55e8a36aa75beab8fdcd4f1201dfd4b3d9c86f3c373f99024' # HL C157; two zero stores
assert sha(capture[0x1ac8:0x1ad1])=='a2e8cbfe18f88b7694a5f98bca57b84e2d8e95ee0c3c5790938fabc92e2738c9' # increment 16-bit count
assert sha(capture[0x1ad4:0x1ae4])=='b28d2bb6e3119f446080ebebf2f4e09c1eaaab1f5050fb645d14aeefb1f7a17a'
assert sha(capture[0x1a1c:0x1a25])=='a83bca10a6187d5e0895c826ea9ea81399e1e9b5e32c82e37cdd892bf2a9bf98' # count multiplied by 4
assert sha(capture[0x1a33:0x1a39])=='e21e3dd89f69e4602b65a1c63b9558e32a10d93cddd3a1d762c757724b7f49f9' # index base
assert sha(capture[0x6efb:0x6f04])=='effde77fafa7dda35bb0778c1c3cc03a1bc61be9e88aadb182cc2fb475effe13' # index base in draw path
# Capture title pointer built in native main-menu stack frame.
assert sha(capture[0x4f34:0x4f3b])=='4e934b6cab5b2adbfd7a9ef633f93de91e39c5e8ce66cb4246829dcff9e77911' # stores 4FED to first pointer
# Stock metadata destination offset includes E4 attribute and 4CC4 allocator requests E5 bytes.
assert sha(capture[0x1fef:0x1ff9])=='77bf1ef6f9737f3c852b762f91948ff5aa6acd8200f6e5d71455ab1bfdbc5b11' # metadata attribute offset E4
assert sha(capture[0x6d97:0x6d9c])=='75638eaace431daae41d0884f8385cd55192a826206cf294702fb1b7b4c3ea92'
# Same-length UI text only. Verify NUL before/after, and uniqueness in capture.
patches=[(0x4fed,b'Main Menu',b'PIXSEL OS'),(0x7016,b'page: ',b'PX OS ')]
candidate=bytearray(capture)
for offset,old,new in patches:
    assert len(old)==len(new)
    assert capture.count(old+b'\0')==1
    assert capture[offset:offset+len(old)+1]==old+b'\0'
    assert 0x800<=offset<offset+len(old)<0x8000
    candidate[offset:offset+len(old)]=new
candidate=bytes(candidate)
diff=[i for i,(a,b) in enumerate(zip(capture,candidate)) if a!=b]
expected=[off+i for off,old,new in patches for i,(a,b) in enumerate(zip(old,new)) if a!=b]
assert diff==expected and len(diff)==14
assert candidate[:0x800]==capture[:0x800]
# Everything outside exact UI text is identical. Transport code spans also unchanged.
transport=[(0x0219,0x022e),(0x03b7,0x0452),(0x0f54,0x1017),(0x1017,0x1246),
           (0x1246,0x1283),(0x1283,0x1342),(0x1401,0x143c)]
for a,b in transport:
    assert capture[a:b]==candidate[a:b]
inverse=bytearray(candidate)
for off,old,new in patches: inverse[off:off+len(old)]=old
assert bytes(inverse)==capture
ck=lambda b:{'header_stored':b[0x14d],'header_computed':(-sum(b[0x134:0x14d])-25)&255,
             'global_stored':int.from_bytes(b[0x14e:0x150],'big'),
             'global_computed':(sum(b[:0x14e])+sum(b[0x150:]))&65535}
count=lambda a,b:sum(x!=y for x,y in zip(a,b))
print(json.dumps({
    'status':'IN_MEMORY_AUDIT_ONLY; NO ROM OUTPUT; NOT HARDWARE QUALIFIED',
    'capture_sha256':sha(capture),'archive_sha256':sha(archive),'in_memory_candidate_sha256':sha(candidate),
    'labels':[{'offset':hex(a),'length':len(b),'changed':count(b,c),'null_unchanged':True} for a,b,c in patches],
    'total_changed_bytes':len(diff),'changed_offsets':[hex(i) for i in diff],
    'lower_0800_identical':True,'transport_regions_unchanged':True,'inverse_matches_exact_capture':True,
    'calls_verified':{hex(a):hex(b) for a,b in calls.items()},
    'stock_directory_table':{'count_address':'C157-C158','locator_start':'C15E','locator_bytes':4,'entries_upper_bound':1024,'highest_possible_end':'D15D'},
    'header_checksums':{'capture':ck(capture),'archive':ck(archive),'in_memory_candidate':ck(candidate)},
    'archive_vs_capture':{'whole_image_different_bytes':count(capture,archive),'lower_0800_different_bytes':count(capture[:0x800],archive[:0x800]),
    'overlay_0800_7fff_different_bytes':count(capture[0x800:],archive[0x800:]),
    'main_menu_offset_archive':hex(archive.find(b'Main Menu\0')),'main_menu_offset_capture':'0x4fed',
    'page_label_offset_archive':hex(archive.find(b'page: \0')),'page_label_offset_capture':'0x7016'},
    'new_cartridge_io_added':False,'physical_writes':False,'files_written':False
},indent=2))
