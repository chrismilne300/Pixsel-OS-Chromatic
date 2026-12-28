"""Host-only ctypes bridge around exact recovered R17 native C catalogue."""
import ctypes as C
from pathlib import Path
from threading import RLock
_LOCK = RLock()   # Original Petit FAT and provider use process-global state.
_STATUS = ("OK", "NOT_READY", "PATH", "IO", "LIMIT", "PAGE_RANGE")
class Entry(C.Structure):
    _fields_ = [("name", C.c_char * 13), ("kind", C.c_uint8), ("bytes", C.c_uint32)]
class Page(C.Structure):
    _fields_ = [("entries", Entry * 6), ("fingerprint", C.c_uint32),
                ("total", C.c_uint16), ("epoch", C.c_uint16),
                ("count", C.c_uint8), ("valid", C.c_uint8), ("more", C.c_uint8)]
READ = C.CFUNCTYPE(C.c_int, C.c_uint32, C.POINTER(C.c_uint8))
class Catalogue:
    def __init__(self, libpath=None):
        self.lib = C.CDLL(str(Path(libpath or Path(__file__).with_name("libcatalogue.so")).resolve()))
        L = self.lib
        L.r26_page.argtypes = [C.c_char_p, C.c_uint8, C.c_uint32, C.c_uint16, READ, C.POINTER(Page)]
        L.r26_page.restype = C.c_uint8
        for name, typ in (("r26_read_count", C.c_uint16), ("r26_sticky", C.c_uint8),
                          ("r26_page_size", C.c_size_t), ("r26_entry_size", C.c_size_t)):
            f = getattr(L,name); f.argtypes=[]; f.restype=typ
        if L.r26_page_size()!=C.sizeof(Page) or L.r26_entry_size()!=C.sizeof(Entry):
            raise RuntimeError("Host C/ctypes ABI mismatch")
    def page(self, path, page, read_sector, capacity, epoch=1):
        if not isinstance(path,str) or "\0" in path: raise ValueError("Invalid path")
        if not isinstance(page,int) or not 0<=page<=255: raise ValueError("Page outside uint8")
        if not isinstance(capacity,int) or not 0<=capacity<=0xffffffff: raise ValueError("Capacity outside uint32")
        if not isinstance(epoch,int) or not 0<=epoch<=0xffff: raise ValueError("Epoch outside uint16")
        pathbytes=path.encode("ascii")
        out=Page()
        lbas=[]
        errors=[]
        @READ
        def read(lba, dest):
            lbas.append(lba)
            try:
                raw=read_sector(lba)
                if not isinstance(raw,(bytes,bytearray,memoryview)) or len(raw)!=512:
                    errors.append("Rejected or malformed sector")
                    return 0
                raw=bytes(raw)
                if len(raw)!=512: return 0
                C.memmove(dest,raw,512)
                return 1
            except Exception as ex:
                errors.append(f"{type(ex).__name__}: {ex}")
                return 0
        with _LOCK:
            status=self.lib.r26_page(pathbytes,page,capacity,epoch,read,C.byref(out))
            calls=self.lib.r26_read_count(); sticky=bool(self.lib.r26_sticky())
        zeroed=not any(bytes(out))
        valid=status==0 and out.valid==1
        if (status!=0 and not zeroed) or (status==0 and not valid):
            raise RuntimeError("R17 catalogue invariant failed")
        entries=[{"name":e.name.decode("ascii"),"kind":int(e.kind),"bytes":int(e.bytes)}
                 for e in out.entries[:out.count]] if valid else []
        return {"status":status,"status_name":_STATUS[status],"valid":valid,"entries":entries,
                "total":int(out.total),"fingerprint":int(out.fingerprint),"epoch":int(out.epoch),
                "more":bool(out.more),"provider_calls":int(calls),"sticky":sticky,
                "raw_zeroed":zeroed,"lbas":lbas,"errors":errors}
