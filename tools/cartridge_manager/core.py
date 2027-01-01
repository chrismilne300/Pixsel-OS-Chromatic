"""Pixsel OS • X7 cartridge manager. No device discovery, programming or raw disk I/O."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from datetime import datetime, timezone
import json
import os
import re
import shutil
import stat
import uuid

MiB = 1 << 20
MAPPERS = {0: 'ROM', 1: 'MBC1', 2: 'MBC1', 3: 'MBC1', 5: 'MBC2', 6: 'MBC2',
           0x0F: 'MBC3', 0x10: 'MBC3', 0x11: 'MBC3', 0x12: 'MBC3', 0x13: 'MBC3',
           **{i:'MBC5' for i in range(0x19, 0x1F)}}
RAM = (0, 2048, 8192, 32768, 131072, 65536)

@dataclass(frozen=True)
class RomInfo:
    ext: str
    mapper: str
    ram: int
    rtc: bool
    global_ok: bool

def inspect_rom(rom: bytes) -> RomInfo:
    if not 32768 <= len(rom) <= 8 * MiB or rom[0x104:0x108] != bytes.fromhex('ceed6666'):
        raise ValueError('Expected a GB/GBC image with a standard cartridge header.')
    if (sum(rom[0x134:0x14e]) + 25) & 255:
        raise ValueError('Header checksum mismatch. Back up the game again.')
    typ, code, ram = rom[0x147:0x14a]
    if code > 8 or len(rom) != 32768 << code:
        raise ValueError('ROM length differs from the cartridge header.')
    if typ not in MAPPERS or ram >= len(RAM):
        raise ValueError(f'Unsupported mapper or RAM code ({typ:02X}/{ram:02X}). Keep the raw backup.')
    mapper = MAPPERS[typ]
    if typ in (5,6):
        if ram:
            raise ValueError('Inconsistent MBC2 header.')
        size = 512
    else:
        size = RAM[ram]
        if bool(size) != (typ in (2, 3, 0x10, 0x12, 0x13, 0x1a, 0x1b, 0x1d, 0x1e)):
            raise ValueError('RAM size conflicts with the mapper.')
    if code > {'ROM':0, 'MBC1':6, 'MBC2':3, 'MBC3':6, 'MBC5':8}[mapper]:
        raise ValueError('Image exceeds the standard mapper size.')
    if (mapper != 'MBC5' and size > 32768) or (typ >= 0x1c and size > 65536):
        raise ValueError('Nonstandard mapper RAM size.')
    actual = (sum(rom) - rom[0x14e] - rom[0x14f]) & 65535
    return RomInfo('.gbc' if rom[0x143] & 128 else '.gb', mapper, size, typ in (15,16),
                   actual == int.from_bytes(rom[0x14e:0x150], 'big'))

def check_save(info: RomInfo, save: bytes):
    if not info.ram or len(save) != info.ram:
        raise ValueError(f'Expected {info.ram} bytes of raw save RAM. Received {len(save)}. '
                         'No padding, trimming, save states or appended clock data are supported.')

def safe_name(name: str) -> str:
    # Avoid the GBCOS v1.06 special case for exactly 11-byte dotted names.
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 _-]{11,39}', name) or name.endswith(' '):
        raise ValueError('Use a 12–40 character game name starting with a letter or digit. '
                         'Use plain English letters, numbers, spaces, dashes or underscores.')
    return name

def digest(data):
    return sha256(data).hexdigest()

def _plain(path):
    st = path.lstat()
    if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400:
        raise ValueError('Links and junctions are not allowed here: ' + str(path))
    return st

def read(path, maximum):
    path = Path(path)
    st = _plain(path)
    if not stat.S_ISREG(st.st_mode) or not 0 < st.st_size <= maximum:
        raise ValueError(f'{path.name} is empty, not a regular file or larger than {maximum} bytes.')
    with path.open('rb') as fp:
        data = fp.read(maximum + 1)
    if len(data) != st.st_size or _plain(path).st_mtime_ns != st.st_mtime_ns:
        raise ValueError('Source changed during the read. Start again.')
    return data

@dataclass(frozen=True)
class Game:
    name: str
    rom: bytes
    save: bytes | None
    info: RomInfo

    def __post_init__(self):
        safe_name(self.name)
        if inspect_rom(self.rom) != self.info:
            raise ValueError('ROM metadata changed.')
        if self.save is not None:
            check_save(self.info, self.save)

    @property
    def files(self):
        items = [('Games/' + self.name + self.info.ext, self.rom)]
        if self.save is not None:
            items.append(('GBCSYS/SAVE/' + self.name + '.srm', self.save))
        return items

    @property
    def notes(self):
        notes = []
        if self.info.rtc:
            notes.append('Only game progress transfers. Keep the original clock data separately.')
        if self.info.ram and self.save is None:
            notes.append('ROM only. This copy will start without your previous save.')
        if not self.info.global_ok:
            notes.append('Global ROM checksum mismatch. Check your source before playing.')
        return notes

def load_game(rom, save=None, name=None):
    rom = Path(rom)
    if rom.suffix.lower() not in ('.gb','.gbc'):
        raise ValueError('Select a .gb or .gbc image.')
    image = read(rom, 8 * MiB)
    info = inspect_rom(image)
    raw = None
    if save is not None:
        save = Path(save)
        if save.suffix.lower() not in ('.srm','.sav') or save.stem.casefold() != rom.stem.casefold():
            raise ValueError('Choose the matching raw .sav or .srm with the same base name as the ROM.')
        raw = read(save, 131072)
    if not name:
        title = re.sub('[^A-Za-z0-9 _-]', ' ', rom.stem).strip(' _-')[:30].rstrip() or 'Game'
        name = title + ' ' + digest(image + (raw or b''))[:10]
    return Game(name, image, raw, info)

def _folder(parent, name, *, required=True):
    entries = [p for p in parent.iterdir() if p.name.casefold() == name.casefold()]
    if len(entries) > 1:
        raise ValueError('Ambiguous folder: ' + name)
    if not entries and not required:
        return parent / name
    if not entries or not stat.S_ISDIR(_plain(entries[0]).st_mode):
        raise ValueError('Choose an initialised X7 microSD root. Missing ' + name + ' folder.')
    return entries[0]

def card(root):
    root = Path(root).absolute()
    if not stat.S_ISDIR(_plain(root).st_mode):
        raise ValueError('Choose the X7 root folder.')
    # Never format or initialise an arbitrary volume. Require the OS and its save directory.
    saves = _folder(_folder(root, 'GBCSYS'), 'SAVE')
    games = _folder(root, 'Games', required=False)
    return root, games, saves

def _walk(root):
    stack = [root]
    while stack:
        current = stack.pop()
        for p in current.iterdir():
            if current == root and p.name.casefold() in ('system volume information', '$recycle.bin', '.trashes', '.spotlight-v100'):
                continue
            if stat.S_ISDIR(_plain(p).st_mode):
                stack.append(p)
            else:
                yield p

def plan(root, game):
    root, games, saves = card(root)
    for p in _walk(root):
        if p.stem.casefold() == game.name.casefold() and p.suffix.lower() in (
                '.gb', '.gbc', '.srm', '.sav', '.rtc'):
            raise FileExistsError(f'Name already used by {p.relative_to(root)}. Choose a new game name.')
    pairs = [(games / (game.name + game.info.ext), game.rom)]
    if game.save is not None:
        pairs.append((saves / (game.name + '.srm'), game.save))
    for path, data in pairs:
        if path.parent.exists() and sum(1 for _ in path.parent.iterdir()) >= 1000:
            raise ValueError(f'{path.parent} already has 1000 entries.')
        if os.path.lexists(path):
            raise FileExistsError(str(path))
    if shutil.disk_usage(root).free < sum(len(d) for _,d in pairs) + MiB:
        raise ValueError('Insufficient free space for the files and filesystem overhead.')
    return pairs

def _write_new(path, data):
    with path.open('xb') as fp:
        fp.write(data)
        fp.flush()
        os.fsync(fp.fileno())
    if read(path, len(data)) != data:
        raise OSError(f'Readback mismatch for {path.name}. Keep all source files.')

def _publish(staged, final):
    """Publish an already verified file, with no replace even on a last-second collision."""
    import sys
    if os.name == 'nt':
        # os.rename never replaces an existing Windows file.
        os.rename(staged, final)
    elif sys.platform.startswith('linux'):
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        fn = getattr(libc, 'renameat2', None)
        if fn is None:
            raise OSError('This system lacks no-replace rename.')
        fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        fn.restype = ctypes.c_int
        if fn(-100, os.fsencode(staged), -100, os.fsencode(final), 1):
            err = ctypes.get_errno()
            raise OSError(err, os.strerror(err), str(final))
    else:
        # On other systems fail closed if the filesystem cannot create a hard link.
        os.link(staged, final)
        staged.unlink()
    if os.name == 'posix':
        fd = os.open(final.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

def _receipt(path, report):
    _write_new(path, (json.dumps(report, indent=2, ensure_ascii=True) + '\n').encode())

def session_path(base, label='X7'):
    return Path(base) / (label + '-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:8])

def _outside(root, dest):
    if Path(dest).resolve().is_relative_to(Path(root).resolve()):
        raise ValueError('Keep backups and receipts on your computer, outside the X7 card.')

def _report(action, files):
    return {'schema':'pixsel.x7/1', 'action':action,
            'utc':datetime.now(timezone.utc).isoformat(),
            'files':[dict(path=str(p), size=len(d), sha256=digest(d)) for p,d in files]}

def install(root, game, session, progress=print):
    """Mounted volume only. No writes until explicitly called after preview."""
    session = Path(session)
    _outside(root, session)
    items = plan(root, game)
    session.mkdir(mode=0o700, parents=True, exist_ok=False)
    result = _report('install', items)
    staging = [(p.with_name('PXS-' + uuid.uuid4().hex[:16] + '.part'), p, d)
               for p, d in items]
    result['staging'] = [str(temp) for temp, _, _ in staging]
    _receipt(session/'plan.json', result)
    try:
        root, games, _ = card(root)
        if not games.exists():
            games.mkdir()
        # No final game entry until both staged copies have been read back.
        for temp, path, data in staging:
            progress('Copying and verifying ' + path.name)
            _write_new(temp, data)
        # Keep any remaining .part files and the PC plan after interruption.
        # Never unlink anything on the card after an uncertain write.
        for temp, path, data in reversed(staging):
            if read(temp, len(data)) != data:
                raise OSError('Staged file changed before publication.')
            _publish(temp, path)
        for path, data in items:
            if read(path, len(data)) != data:
                raise OSError('Final comparison failed for ' + path.name)
        _receipt(session/'verified.json', result)
    except Exception as exc:
        raise RuntimeError(f'{exc}\nTransfer incomplete. Do not launch this copy. No automatic retry '
                           f'or removal. Inspect the card and {session / "plan.json"}.') from exc
    return result

def export_game(root, rom, session, progress=print):
    """Retrieve the on-card ROM and any matching raw save/RTC without altering the card."""
    root, _, saves = card(root)
    _outside(root, session)
    session = Path(session)
    rom = Path(rom).absolute()
    if rom.suffix.lower() not in ('.gb', '.gbc') or not rom.resolve().is_relative_to(root.resolve()):
        raise ValueError('Select a game on the chosen X7 volume.')
    matches = [p for p in _walk(root) if p.stem.casefold() == rom.stem.casefold()
               and p.suffix.lower() in ('.gb','.gbc')]
    if len(matches) != 1 or matches[0] != rom:
        raise ValueError('Multiple games share this name or the path is ambiguous. Cannot pair a save safely.')
    image = read(rom, 8*MiB)
    info = inspect_rom(image)
    files = [(rom,image)]
    notes = ['Card contents only. A pending in-cartridge save can be newer.']
    for ext in ('.srm','.rtc'):
        hits = [p for p in saves.iterdir() if p.name.casefold() == (rom.stem + ext).casefold()]
        if len(hits) > 1:
            raise ValueError('Ambiguous save filename.')
        if hits:
            blob = read(hits[0], MiB)
            files.append((hits[0],blob))
            if ext == '.srm' and len(blob) != info.ram:
                notes.append('Nonstandard save size. Archived exactly without conversion.')
        elif ext == '.srm' and info.ram:
            notes.append('No matching .srm found. Only available files were backed up.')
    session.mkdir(mode=0o700, parents=True, exist_ok=False)
    for path, data in files:
        progress('Backing up ' + path.name)
        _write_new(session/path.name, data)
        if read(path, len(data)) != data:
            raise ValueError('Card changed during backup. Keep all files and check the source.')
    result = _report('backup', files)
    result['notes'] = notes
    _receipt(session/'verified.json', result)
    return result
