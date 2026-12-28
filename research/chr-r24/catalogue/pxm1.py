"""PXM1 manifest codec. Input keys must be ACTUAL verified post-transfer 8.3 aliases.
Pure bytes only. No filesystem reads/writes, no alias generation, no allocation or save access.
"""
import re,struct,zlib
HEADER=struct.Struct('<4sBBHII')
RECORD=struct.Struct('<11sIB32s')
MAX_RECORDS=256
SAFE="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-~$!#%&'()@^`{}"
TITLE_SAFE=frozenset(SAFE+" .")
def sfkey(alias):
    if not isinstance(alias,str) or alias.count(".")!=1 or not alias.isascii():
        raise ValueError("expected exact verified uppercase SFN")
    name,ext=alias.split(".")
    if not 1<=len(name)<=8 or not all(c in SAFE for c in name) or ext not in ("GB","GBC"):
        raise ValueError("unsupported SFN")
    return (name.ljust(8)+ext.ljust(3)).encode("ascii")
def validate_title(title):
    if not isinstance(title,str) or not 1<=len(title)<=32 or title.strip(" ")!=title or not all(c in TITLE_SAFE for c in title):
        raise ValueError("native title: 1-32 approved uppercase ASCII glyphs, no outer spaces")
    return title.encode("ascii")
def validate_records(rows):
    if len(rows)>MAX_RECORDS: raise ValueError("too many records")
    entries=[]
    for alias,size,title in rows:
        key=sfkey(alias)
        if type(size) is not int or not 1<=size<=0xffffffff:
            raise ValueError("positive uint32 file size required")
        t=validate_title(title)
        entries.append((key,size,len(t),t))
    entries.sort(key=lambda row:row[0])
    if any(a[0]==b[0] for a,b in zip(entries,entries[1:])):
        raise ValueError("duplicate SFN")
    return entries
def pack(rows):
    """Rows are (actual verified SFN, byte length, approved display title)."""
    entries=validate_records(rows)
    payload=b"".join(RECORD.pack(*e) for e in entries)
    return HEADER.pack(b"PXM1",1,48,len(entries),len(payload),zlib.crc32(payload))+payload
def unpack(blob):
    if not isinstance(blob,(bytes,bytearray)) or not HEADER.size<=len(blob)<=HEADER.size+MAX_RECORDS*RECORD.size:
        raise ValueError("manifest size")
    magic,ver,rec,n,count,crc=HEADER.unpack_from(blob)
    payload=blob[HEADER.size:]
    if (magic,ver,rec)!=(b"PXM1",1,48) or n>MAX_RECORDS or count!=n*48 or count!=len(payload) or zlib.crc32(payload)!=crc:
        raise ValueError("bad header/CRC")
    out=[];last=None
    for i in range(n):
        raw,size,length,title=RECORD.unpack_from(payload,i*48)
        if not 1<=length<=32 or any(title[length:]) or (last is not None and last>=raw):
            raise ValueError("bad length, padding or duplicate/out-of-order alias")
        alias=raw[:8].decode('ascii').rstrip(' ')+"."+raw[8:].decode('ascii').rstrip(' ')
        if sfkey(alias)!=raw or not size: raise ValueError("invalid key or size")
        t=title[:length].decode('ascii');validate_title(t)
        out.append((alias,size,t));last=raw
    return out
