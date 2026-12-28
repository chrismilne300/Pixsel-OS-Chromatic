"""Compare existing local cold-ROM-window files offline. No programmer or device API."""
import argparse,hashlib,json,os,stat,zipfile,io
from pathlib import Path
SIZE=32768
ARCHIVE_SHA="c220c25a96197b3cc84db7f6209f2c7d239abb12513b2f4af63121debc594455"
REFERENCE_SHA="a4f92e994d86add9cc075aec73055aaa5419bea1233f6026dee299b305e466ae"
def sha(b):return hashlib.sha256(b).hexdigest()
def ordinary_file(path,size=None):
 p=Path(path);before=p.lstat()
 if not stat.S_ISREG(before.st_mode):raise ValueError("only ordinary local files")
 if size is not None and before.st_size!=size:raise ValueError("wrong window length")
 with p.open("rb") as fp:
  got=os.fstat(fp.fileno())
  if not stat.S_ISREG(got.st_mode) or (got.st_dev,got.st_ino)!=(before.st_dev,before.st_ino):raise ValueError("identity changed")
  data=fp.read() if size is None else fp.read(size+1);after=os.fstat(fp.fileno())
 if (got.st_size,got.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError("input changed during read")
 if size is not None and len(data)!=size:raise ValueError("wrong window length")
 return data,(got.st_dev,got.st_ino)
def reference(archive):
 raw,_=ordinary_file(archive)
 if sha(raw)!=ARCHIVE_SHA:raise ValueError("owner archive SHA256 mismatch")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  if z.getinfo("EDGB/GBOS.GB").file_size!=SIZE:raise ValueError("member length")
  data=z.read("EDGB/GBOS.GB")
 if sha(data)!=REFERENCE_SHA:raise ValueError("archive member SHA256 mismatch")
 return data
def header_info(b):
 return dict(length=len(b),mapper_code=b[0x147],rom_size_code=b[0x148],header_checksum_valid=((-sum(b[0x134:0x14d])-25)&255)==b[0x14d])
def compare(a,b,ref):
 if any(type(x) is not bytes or len(x)!=SIZE for x in (a,b,ref)):raise ValueError("exact 32 KiB files required")
 r=dict(first_sha256=sha(a),second_sha256=sha(b),reference_sha256=sha(ref),first_header=header_info(a),second_header=header_info(b),reference_header=header_info(ref),independent_acquisition_proven=False,physical_mode_qualified=False,device_writes=0)
 if a!=b:
  r.update(status="INCONSISTENT_CAPTURE",capture_difference_bytes=sum(x!=y for x,y in zip(a,b)));return r
 diff=[i for i,(x,y) in enumerate(zip(a,ref)) if x!=y]
 r.update(status="CONSISTENT_DIFFERENT_WINDOW" if diff else "EXACT_WINDOW_MATCH",reference_difference_bytes=len(diff),difference_regions_4k=sorted(set(i//4096 for i in diff)))
 return r
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive");p.add_argument("first",nargs="?");p.add_argument("second",nargs="?");a=p.parse_args()
 ref=reference(a.archive)
 if a.first is None and a.second is None:r=dict(status="REFERENCE_ONLY",archive_sha256=ARCHIVE_SHA,member_sha256=sha(ref),header=header_info(ref),hardware_capture=False)
 elif a.first is not None and a.second is not None:
  x,ix=ordinary_file(a.first,SIZE);y,iy=ordinary_file(a.second,SIZE)
  if ix==iy:raise SystemExit("Refusing same local file identity twice")
  r=compare(x,y,ref)
 else:p.error("either two capture files or no capture file")
 print(json.dumps(r,indent=2))
if __name__=="__main__":main()
