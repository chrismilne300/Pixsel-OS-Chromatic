"""Saved-frame OCR only. No USB, SD, serial, sockets, or device file access."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import stat
import subprocess
from pathlib import Path
from PIL import Image

FORMATS = {(160, 144), (320, 288)}
ROM = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _().+&'!-]{0,63}\.(?:gb|gbc)$", re.IGNORECASE)


def read_saved(path: Path, size: int) -> bytes:
    """Only exact-length regular files; no special nodes or symlinks."""
    if size not in {w*h*2 for w,h in FORMATS}:
        raise ValueError("unsupported frame size")
    before = os.lstat(path)
    if not stat.S_ISREG(before.st_mode) or before.st_size != size:
        raise ValueError("only exact-length regular saved frames")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as src:
        first = os.fstat(src.fileno())
        identity = lambda s: (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if not stat.S_ISREG(first.st_mode) or identity(first) != identity(before):
            raise ValueError("frame source changed")
        raw = src.read(size + 1)
        if len(raw) != size or identity(os.fstat(src.fileno())) != identity(first):
            raise ValueError("frame changed during read")
        return raw


def luminance(frame: bytes, width: int, height: int) -> Image.Image:
    """YUY2 = Y0 U Y1 V; OCR needs luminance only."""
    if (width,height) not in FORMATS or len(frame) != width*height*2:
        raise ValueError("unsupported or partial YUY2 frame")
    # Uncompressed YUY2 uses BT.601 limited-range; grayscale normalize Y16..235.
    pixels = frame[::2]
    lut = [max(0,min(255,round((x-16)*255/219))) for x in range(256)]
    return Image.frombytes("L",(width,height),bytes(lut[v] for v in pixels))


def ocr_tsv(img: Image.Image) -> str:
    output = io.BytesIO()
    img.save(output,format="PNG")
    proc = subprocess.run(
        ["tesseract","stdin","stdout","-l","eng","--psm","6","tsv"],
        input=output.getvalue(),capture_output=True,timeout=10,check=True,
    )
    return proc.stdout.decode("utf-8","strict")


def parse_lines(tsv: str, *, threshold=75.0) -> tuple[str,...]:
    """Reject low-confidence, ambiguous and incomplete ROM line candidates.

    Ignore labels and rows with no complete ROM extension. This is not a full
    filename parser: OCR text is an observation only, never a storage path.
    """
    groups = {}
    for row in csv.DictReader(io.StringIO(tsv),delimiter="\t"):
        if row["level"]!="5" or not row["text"].strip():
            continue
        key = tuple(row[x] for x in ("page_num","block_num","par_num","line_num"))
        groups.setdefault(key,[]).append((row["text"].strip(),float(row["conf"])))
    entries = []
    for words in groups.values():
        value=" ".join(x[0] for x in words)
        if not ROM.fullmatch(value) or ".." in value:
            continue
        if any(not math.isfinite(c) or c < threshold for _,c in words):
            continue
        if value.casefold() in {x.casefold() for x in entries}:
            raise ValueError("ambiguous duplicate visible names")
        entries.append(value)
    return tuple(entries)


def inspect_frames(frames: list[bytes], width:int,height:int,crop:tuple[int,int,int,int],
                   *, recognizer=ocr_tsv) -> dict:
    """Compare OCR across exactly three saved frames, without asserting freshness."""
    if len(frames)!=3:
        raise ValueError("exactly three saved frames required")
    x,y,w,h=crop
    if (width,height) not in FORMATS or min(x,y)<0 or w<8 or h<8 or x+w>width or y+h>height:
        raise ValueError("crop bounds")
    readings=[]; hashes=[]
    for frame in frames:
        gray=luminance(frame,width,height).crop((x,y,x+w,y+h))
        # Caller must verify that all line edges are visible; no automatic
        # truncation detection. No automatic
        # frame semantic/liveness claims. Invert dark background explicitly
        # by preprocessing upstream if needed; current fixture tests light bg.
        scale=480/width
        gray=gray.resize((round(gray.width*scale),round(gray.height*scale)),Image.Resampling.BICUBIC)
        readings.append(parse_lines(recognizer(gray)))
        hashes.append(hashlib.sha256(frame).hexdigest())
    if not readings[0] or not all(x==readings[0] for x in readings):
        raise ValueError("no stable, complete visible ROM names")
    return {
        "source":"saved_yuy2_frames",
        "qualification":"visual_observation_only",
        "visible_text":[{"label":x,"confidence":"ocr_agrees_three_frames"} for x in readings[0]],
        "frame_sha256":hashes,
        "distinct_frame_digests":len(set(hashes)),
        "freshness_verified":False,
        "live_device_verified":False,
        "filesystem_verified":False,
        "complete_directory_verified":False,
        "rom_bytes_verified":False,
        "transfer_allowed":False,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width",type=int,required=True)
    p.add_argument("--height",type=int,required=True)
    p.add_argument("--crop",type=int,nargs=4,required=True,metavar=("X","Y","W","H"))
    p.add_argument("frames",type=Path,nargs=3)
    args=p.parse_args()
    if (args.width,args.height) not in FORMATS: p.error("unsupported YUY2 format")
    result=inspect_frames([read_saved(x,args.width*args.height*2) for x in args.frames],args.width,args.height,tuple(args.crop))
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
