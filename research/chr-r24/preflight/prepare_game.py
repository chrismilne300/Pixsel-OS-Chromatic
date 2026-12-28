"""Host-only preflight for existing transfer app; no network or device writes."""
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import PurePosixPath
import unicodedata,io
from PIL import Image
from pxa import encode_pxa,validate_pxa
MIN_ROM,MAX_ROM=336,4*1024*1024 # existing R12 sender bounds
GLYPHS=set(" ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.~$!#%&'()@^`{}-")
RESERVED={"EDGB","SAVE","SAVES","SNAP","FIRMWARE","SYSTEM VOLUME INFORMATION","PIXSEL"}
DOS={"CON","PRN","AUX","NUL"}|{f"{p}{n}" for p in ("COM","LPT") for n in range(1,10)}
def digest(b): return sha256(b).hexdigest()
def titles(title,override=None):
    title=unicodedata.normalize("NFC",title).strip()
    if not title or len(title)>80 or any(unicodedata.category(c).startswith("C") for c in title):
        raise ValueError("use 1–80 visible title characters")
    native="".join(c for c in unicodedata.normalize("NFKD",title) if not unicodedata.combining(c)).upper() if override is None else override.upper()
    native=native.strip()
    if not (1<=len(native)<=32 and set(native)<=GLYPHS):
        raise ValueError("enter a 1–32 character supported native title preview")
    return title,native
def validate_path(path):
    if not path or len(path)>240 or path.startswith("/") or "\\" in path:raise ValueError("unsafe relative path")
    parts=path.split("/")
    if len(parts)>5:raise ValueError("path depth")
    for part in parts:
        if (not part or part in {".",".."} or part[-1] in ". " or part[0]==" " or len(part)>120 or
            any(c in '<>:"|?*' or unicodedata.category(c).startswith("C") for c in part) or
            part.upper() in RESERVED or part.split(".")[0].upper() in DOS):
            raise ValueError("unsafe path component")
    if PurePosixPath(path).suffix.lower() not in {".gb",".gbc"}:raise ValueError("not GB/GBC")
@dataclass(frozen=True)
class Prepared:
    proposed_path:str
    source_filename:str
    rom:bytes
    title:str
    native_title:str
    cover:bytes|None
    def receipt(self):
        return {"schema":"CHR-R24 local-preflight/1","source_filename":self.source_filename,
          "proposed_path":self.proposed_path,"rom_bytes":len(self.rom),"rom_sha256":digest(self.rom),
          "display_title":self.title,"native_title":self.native_title,
          "cover_bytes":len(self.cover) if self.cover is not None else 0,
          "cover_sha256":digest(self.cover) if self.cover is not None else None,
          "actual_sfn":None,"device_binding":False,"wire_transfer_performed":False}
    def edit_title(self,title,native_override=None):
        label,native=titles(title,native_override)
        return replace(self,title=label,native_title=native)
def prepare_game(*,rom,source_filename,proposed_path,title=None,native_override=None,image_bytes=None):
    if not isinstance(rom,bytes) or not MIN_ROM<=len(rom)<=MAX_ROM:raise ValueError("outside existing R12 size bounds")
    if "/" in source_filename or "\\" in source_filename:raise ValueError("source filename only")
    validate_path(source_filename);validate_path(proposed_path)
    if PurePosixPath(source_filename).suffix.lower()!=PurePosixPath(proposed_path).suffix.lower():raise ValueError("extension changed")
    label,native=titles(PurePosixPath(source_filename).stem if title is None else title,native_override)
    cover=None
    if image_bytes is not None:
        if not isinstance(image_bytes,bytes) or len(image_bytes)>16*1024*1024:raise ValueError("image size")
        with Image.open(io.BytesIO(image_bytes)) as image:
            if image.width*image.height>16_000_000:raise ValueError("image pixel bound")
            if getattr(image,"n_frames",1)!=1:raise ValueError("single-frame cover only")
            cover=encode_pxa(image)
        validate_pxa(cover)
    return Prepared(proposed_path,source_filename,rom,label,native,cover)
