"""CHR-R93: read-only X7 catalogue/backup core, offline qualification only.

Use the pinned Shiny Relay FAT32 parser with an injected read-sector source.
Do not expose a live serial CLI until firmware, card and recovery gates pass.
No card writes, arm, raw-device open or firmware commands are implemented here.
"""
from pathlib import Path, PurePosixPath
from dataclasses import dataclass
import json

from core import inspect_rom, check_save, digest, _write_new


class ReadOnlyIO:
    """Fresh bounded sector cache; deliberately lacks Overlay.edit()."""
    def __init__(self, disk):
        self.disk = disk
        self.cache = {}

    def read(self, lba):
        if type(lba) is not int or not 0 <= lba < self.disk.sectors:
            raise ValueError("Sector outside card")
        if lba not in self.cache:
            data = self.disk.read_sector(lba)
            if len(data) != 512:
                raise ValueError("Short sector read")
            if len(self.cache) >= 65536:
                raise ValueError("Read-only session sector budget exceeded")
            self.cache[lba] = bytes(data)
        return self.cache[lba]


@dataclass(frozen=True, order=True)
class Item:
    path: str
    size: int


def _scan(fat, disk):
    fs = fat.Fat32(ReadOnlyIO(disk))
    audit = fs.audit_reachable()  # chain ownership, truncation, FAT mirrors
    if not fs.resolve("Games").directory or not fs.resolve("GBCSYS/SAVE").directory:
        raise ValueError("Expected X7 catalogue roots")
    if not fs.fat_entry(1) & 0x04000000:
        raise ValueError("FAT reports an I/O error")
    items = []
    pending = [("", fs.root)]
    seen = set()
    while pending:
        parent, cluster = pending.pop()
        if cluster in seen:
            raise ValueError("Repeated directory")
        seen.add(cluster)
        for e in fs.entries(cluster):
            if e.short[:8].rstrip() in (b".", b".."):
                continue
            if not e.name or any(c in e.name for c in ("/", "\\", "\x00")):
                raise ValueError("Unexpected filename")
            path = f"{parent}/{e.name}" if parent else e.name
            if e.directory:
                pending.append((path, e.cluster))
            else:
                items.append(Item(path, e.size))
    return fs, tuple(sorted(items)), audit


def catalogue(fat, disk):
    """Two fresh metadata reads, listing ROM/save/RTC entries only."""
    _, a, _ = _scan(fat, disk)
    _, b, _ = _scan(fat, disk)
    if a != b:
        raise ValueError("Catalogue changed between reads")
    return tuple(i for i in a if PurePosixPath(i.path).suffix.casefold()
                 in (".gb", ".gbc", ".srm", ".sav", ".rtc"))


def _selected(fs, items, rom_path):
    matches = [i for i in items if i.path == rom_path]
    if len(matches) != 1:
        raise ValueError("Use the exact catalogue path")
    p = PurePosixPath(rom_path)
    if p.suffix.casefold() not in (".gb", ".gbc") or not p.parts[0].casefold() == "games":
        raise ValueError("Select a ROM from Games")
    stem = p.stem.casefold()
    same_rom = [i for i in items if PurePosixPath(i.path).stem.casefold() == stem
                and PurePosixPath(i.path).suffix.casefold() in (".gb", ".gbc")]
    if len(same_rom) != 1:
        raise ValueError("Ambiguous ROM stem; cannot associate a save safely")
    rom = fs.read_file(rom_path)
    info = inspect_rom(rom)
    data = {rom_path: rom}
    for exts in ((".srm", ".sav"), (".rtc",)):
        candidates = [i for i in items if PurePosixPath(i.path).stem.casefold() == stem
                      and PurePosixPath(i.path).suffix.casefold() in exts]
        if len(candidates) > 1:
            raise ValueError("Ambiguous matching save/clock")
        if candidates:
            item = candidates[0]
            if PurePosixPath(item.path).parent.as_posix().casefold() != "gbcsys/save":
                raise ValueError("Matching save/clock outside known X7 save folder")
            if not 0 < item.size <= 131072:
                raise ValueError("Unexpected save/clock length")
            raw = fs.read_file(item.path)
            if exts[0] == ".srm":
                check_save(info, raw)
            data[item.path] = raw
    return info, data


def capture(fat, disk, rom_path):
    """Two independent scans and payload reads; no output on disagreement."""
    a, items_a, audit_a = _scan(fat, disk)
    info_a, first = _selected(a, items_a, rom_path)
    b, items_b, audit_b = _scan(fat, disk)
    info_b, second = _selected(b, items_b, rom_path)
    if (items_a, audit_a, info_a, first) != (items_b, audit_b, info_b, second):
        raise ValueError("SD catalogue or payload changed between reads")
    return info_a, first


def archive(fat, disk, rom_path, output):
    """Create a fresh PC backup only. Call after a qualified session in future."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    info, data = capture(fat, disk, rom_path)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    records = []
    for path, payload in data.items():
        ext = PurePosixPath(path).suffix.casefold()
        target = output / ("game" + ext)
        _write_new(target, payload)
        records.append(dict(source=path, file=target.name, size=len(payload), sha256=digest(payload)))
    report = dict(scope="injected sector source; not hardware qualification",
                  verified_twice=True, mapper=info.mapper, expected_save_bytes=info.ram,
                  rom_global_checksum_ok=info.global_ok, files=records,
                  note="SD save may be older than live SRAM; clock data is opaque.")
    _write_new(output / "receipt.json", (json.dumps(report, indent=2) + "\n").encode())
    return report
