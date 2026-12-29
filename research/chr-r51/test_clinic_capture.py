import json
from clinic_capture import *
data = bytes((i * 17 + i // 256) & 255 for i in range(SIZE))
req = b"".join(FRAME.pack(READ,i,0) for i in range(SIZE))
rep = b"".join(FRAME.pack(READ,i,v) for i,v in enumerate(data))
ok = (req,rep)
test_results = []
def check(name, fn):
    fn()
    test_results.append(name)
def deny(*args):
    try:
        compare(*args)
    except Invalid:
        return
    raise AssertionError("unexpected acceptance")
def mutate(blob, offset, value):
    return blob[:offset] + bytes([value]) + blob[offset+1:]
def good():
    d=compare(ok,ok,data)
    assert d["matches_reference"] and not d["actual_hardware_attested"] and not d["recovery_image_qualified"] and not d["sd_controller_qualified"]
def diff():
    d=compare(ok,ok,mutate(data,0x4000,data[0x4000]^1))
    assert d["different_byte_count"]==1 and d["first_different_offset"]==0x4000 and d["lower_bank_matches"] and not d["upper_bank_matches"]
check("two complete maps, exact reference",good)
check("bank mismatch classified",diff)
check("short request",lambda:deny((req[:-1],rep),ok,data))
check("truncated response",lambda:deny((req,rep[:-4]),ok,data))
check("excess packet",lambda:deny((req+req[:4],rep+rep[:4]),ok,data))
check("write command",lambda:deny((mutate(req,0,3),rep),ok,data))
check("flash command",lambda:deny((mutate(req,0,4),rep),ok,data))
check("nonzero reserved byte",lambda:deny((mutate(req,3,1),rep),ok,data))
check("request outside ROM",lambda:deny((mutate(req,2,0xA0),rep),ok,data))
check("reply high-bit alias",lambda:deny((req,mutate(rep,2,0x40)),ok,data))
check("reply low-bit mismatch",lambda:deny((req,mutate(rep,1,1)),ok,data))
check("reply id mismatch",lambda:deny((req,mutate(rep,0,1)),ok,data))
check("swapped response packets",lambda:deny((req,rep[4:8]+rep[:4]+rep[8:]),ok,data))
check("second map changed",lambda:deny(ok,(req,mutate(rep,3,255)),data))
check("bad reference length",lambda:deny(ok,ok,data[:-1]))
zero=(req,b"".join(FRAME.pack(READ,i,0) for i in range(SIZE)))
check("constant bus data",lambda:deny(zero,zero,data))
print(json.dumps({"test_type":"synthetic offline packet validation","passed":len(test_results),"cases":test_results,"positive":compare(ok,ok,data),"physical_device_access":False},indent=2))
