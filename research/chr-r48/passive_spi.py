"""Offline verifier for normalized, paired MOSI/MISO byte captures.
No device open, no signals driven; never infers physical origin or cart mode.
"""
import argparse, json
from binascii import crc_hqx
from hashlib import sha256
from snapshot_reader import Reader, Refused, components, load_json_file

def require(test, reason):
    if not test:
        raise Refused(reason)

def digest(raw):
    return sha256(raw).hexdigest()

def unhex(s):
    require(type(s) is str and 0 < len(s) <= 2*1024*1024 and
            len(s)%2 == 0 and all(c in "0123456789abcdef" for c in s), "invalid byte capture")
    return bytes.fromhex(s)

def decode(interval, addressing, last):
    """Strict subset: one CMD17 or CMD18(+CMD12) per selected interval.
    An interval starts before command and ends after response/complete stop.
    No searching blindly for 0xfe, no ignoring partial tails.
    """
    require(type(interval) is dict and set(interval)=={"mosi","miso"}, "interval fields")
    tx,rx=unhex(interval["mosi"]),unhex(interval["miso"])
    require(len(tx)==len(rx),"unpaired byte capture")
    n=len(tx); i=0
    def idle():
        nonlocal i
        while i<n and tx[i]==rx[i]==255:
            i+=1
    def frame(cmds):
        nonlocal i
        require(i+6<=n and tx[i] in cmds and tx[i+5]&1, "command frame")
        cmd=tx[i]&63; arg=int.from_bytes(tx[i+1:i+5],"big")
        i+=6
        return cmd,arg
    def response():
        nonlocal i
        idle()
        require(i<n and tx[i]==255 and rx[i]==0,"missing or nonzero R1")
        i+=1
    idle()
    cmd,arg=frame((0x51,0x52))
    require(addressing in ("block","byte"),"addressing mode")
    require(addressing=="block" or arg%512==0,"unaligned byte address")
    lba=arg if addressing=="block" else arg//512
    response()
    out=[]
    while True:
        idle()
        require(i<n and tx[i]==255 and rx[i]==254,"missing data token")
        i+=1
        require(i+514<=n and tx[i:i+514]==b"\xff"*514,"truncated block or concurrent command")
        data=rx[i:i+512]; wire=rx[i+512:i+514]
        require(crc_hqx(data,0)==int.from_bytes(wire,"big"),"wire CRC mismatch")
        require(0<=lba<=last,"LBA outside reference image")
        out.append((lba,data,wire)); lba+=1; i+=514
        idle()
        if cmd==17:
            require(i==n,"unexpected tail after CMD17")
            return out
        if i<n and tx[i]==0x4c:
            _,stoparg=frame((0x4c,))
            require(stoparg==0,"CMD12 argument")
            require(i<n and tx[i]==255,"missing CMD12 stuff byte")
            i+=1
            response()
            while i<n and tx[i]==255 and rx[i]==0:
                i+=1
            require(i<n and tx[i]==rx[i]==255,"missing CMD12 ready")
            idle()
            require(i==n,"unexpected tail after CMD12")
            return out
        # A further complete token is required; gap alone is not a stop.

class Captured:
    """Offline subset of verified sectors. Missing data fails, never zero-fills
    or falls back to reference; no fabricated stock E/cursor for R46 gate.
    Compatible with the unchanged R44 Reader callback."""
    def __init__(self,capture,reference):
        require(type(capture) is dict and set(capture)=={"schema","addressing","intervals"}
                and capture["schema"]=="px48-paired-spi-v1","capture schema")
        require(reference.get("schema")=="px44-pc-reference-v1" and
                reference.get("qualification")=="offline_snapshot","reference schema")
        size=reference.get("disk_bytes")
        require(type(size) is int and 0<size<=2**41 and size%512==0,"reference size")
        self.last=size//512-1
        refs={}
        trace=reference.get("trace")
        require(type(trace) is list and 0<len(trace)<=100000,"reference trace")
        for row in trace:
            require(type(row) is dict and set(row)=={"lba","sha256"},"reference row")
            lba,h=row["lba"],row["sha256"]
            require(type(lba) is int and 0<=lba<=self.last and type(h) is str and len(h)==64 and
                    all(c in "0123456789abcdef" for c in h),"reference row value")
            require(lba not in refs or refs[lba]==h,"ambiguous reference")
            refs[lba]=h
        intervals=capture["intervals"]
        require(type(intervals) is list and 0<len(intervals)<=10000,"interval count")
        self.blocks={}; self.trace=[]; self.closed=False; self.client=self
        for interval in intervals:
            for lba,data,wire in decode(interval,capture["addressing"],self.last):
                require(digest(data)==refs.get(lba),"no matching independent reference for LBA")
                require(lba not in self.blocks or data==self.blocks[lba],"inconsistent repeat")
                self.blocks[lba]=data
                self.trace.append({"lba":lba,"sha256":digest(data),"wire_crc":wire.hex()})
        require(0 in self.blocks,"missing MBR")
        m=self.blocks[0]
        require(m[510:]==b"\x55\xaa","MBR signature")
        entries=[m[o:o+16] for o in range(446,510,16) if m[o+4] in (0x0b,0x0c)]
        require(len(entries)==1,"expected one FAT32 partition")
        self.partition=int.from_bytes(entries[0][8:12],"little")
        count=int.from_bytes(entries[0][12:16],"little")
        require(0<self.partition<=self.last and 0<count<=self.last+1-self.partition,"partition bounds")
        require(self.partition in self.blocks,"missing partition boot sector")
        self.reads=0
    def read(self,lba):
        require(not self.closed,"terminal capture session")
        if type(lba) is not int or lba not in self.blocks:
            self.closed=True
            raise Refused("sector absent from capture")
        self.reads+=1
        return self.blocks[lba]
    def report(self):
        return {"schema":"px48-verification-v1","qualification":"offline_capture_comparison",
                "physical_origin_attested":False,"stock_cpu_status_verified":False,
                "physical_controller_mode_verified":False,"whole_capture_no_write_attested":False,
                "partition_lba":self.partition,"observations":len(self.trace),
                "unique_sectors":len(self.blocks),"trace":self.trace}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture"); p.add_argument("reference"); p.add_argument("--library")
    p.add_argument("--directory",default=""); p.add_argument("--rom")
    a=p.parse_args()
    try:
        c=Captured(load_json_file(a.capture),load_json_file(a.reference))
        result=c.report()
        require(a.library or not (a.directory or a.rom),"catalogue library required")
        if a.library:
            with Reader(a.library,c) as r:
                r.mount()
                for name in components(a.directory):r.enter(name)
                result["rows"]=r.rows()
                if a.rom:
                    require(len(components(a.rom))==1 and a.rom.lower().endswith((".gb",".gbc")),"ROM basename")
                    data=r.read(a.rom)
                    result["selected"]={"name":a.rom,"bytes":len(data),"sha256":digest(data)}
        print(json.dumps(result,indent=2))
    except (Refused,OSError,ValueError,UnicodeError) as e:p.exit(1,f"Refused: {e}\n")
if __name__=="__main__":main()
