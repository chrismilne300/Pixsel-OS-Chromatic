"""Pixsel OS experimental X7 USB transport. No auto-detection, flash or retries.

External dependency: https://github.com/twodayslate/shinyrelay/tree/f38b41dc689741e7a51eb4917077999e754c0600/tools
Shiny Relay (GPL-3.0, see upstream NOTICE.md), pyserial 3.5. Use only on the
compatible Shiny Relay MCU+FPGA and the specific X7 save profile documented
in docs/everdrive-usb.md upstream. Even a plan enters a bridge that restarts
the cartridge. Keep the new private session directory on a separate PC disk.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import types
from contextlib import contextmanager

from core import Game, inspect_rom, safe_name

REV = 'f38b41dc689741e7a51eb4917077999e754c0600'
ACTIVE = 'GBCSYS/SAVE/Pokemon Yellow Legacy.srm'
PINS = {
    'everdrive_bridge': '0ae24d078d8809f9e4ba68c3e0ca458f3b9d9a6cac1138680a6010fb3fa59da7',
    'everdrive_fat': '839edd3a7ed9d3b417e7c1decf31af07b9a278492f026ec72ffddcc8463332d5',
}


def _pinned(folder, module, expected):
    # Only load the two reviewed files. Never put a checkout on sys.path.
    path = Path(folder) / (module + '.py')
    source = path.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(source).hexdigest() != expected:
        raise ValueError(f'Wrong Shiny Relay source {path.name}. Need {REV}.')
    name = f'_pixsel_shiny_{module}_{id(source)}'
    obj = types.ModuleType(name)
    obj.__file__ = str(path)
    sys.modules[name] = obj  # dataclasses resolves annotations here
    try:
        exec(compile(source, str(path), 'exec'), obj.__dict__)
    finally:
        del sys.modules[name]
    return obj


def _win_move(tmp, path, replace):
    import ctypes
    from ctypes import wintypes
    move = ctypes.WinDLL('kernel32', use_last_error=True).MoveFileExW
    move.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD)
    move.restype = wintypes.BOOL
    # MOVEFILE_WRITE_THROUGH, plus REPLACE_EXISTING only for status updates.
    if not move(str(tmp), str(path), 8 | int(replace)):
        raise ctypes.WinError(ctypes.get_last_error())


def _win_publish(path, payload, *, replace=False):
    # Upstream uses POSIX directory fsync, which fails on Windows. Flush
    # data before publishing by a same-directory write-through rename.
    path = Path(path)
    tmp = path.with_name(path.name + '.new')
    with tmp.open('xb') as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    _win_move(tmp, path, replace)


def _modules(tools_dir):
    b, f = (_pinned(tools_dir, k, v) for k, v in PINS.items())
    if os.name == 'nt':
        b.durable = _win_publish
        b.state_file = lambda p, data: _win_publish(
            p, (json.dumps(data, indent=2) + '\n').encode(), replace=True)
    return b, f


def _game(name, rom, save):
    if not isinstance(rom, bytes) or not isinstance(save, bytes) or len(save) != 32768:
        raise ValueError('This Shiny Relay pair profile requires a raw 32 KiB save.')
    info = inspect_rom(rom)
    if info.ram != 32768:
        raise ValueError('Unsupported ROM for the Shiny Relay pair profile.')
    return Game(name, rom, save, info)


def _check_names(fs, name):
    # Games in different folders share the cart's single save namespace.
    # Let Shiny Relay reject directory cycles and cross-links before walking.
    fs.check_write()
    destinations = [fs.resolve(path) for path in ('Games', 'GBCSYS/SAVE')]
    if not all(e.directory for e in destinations):
        raise ValueError('Missing Games or GBCSYS/SAVE directory.')
    limited = {e.cluster for e in destinations}
    targets = {(name + ext).casefold() for ext in ('.gb', '.gbc', '.srm', '.sav', '.rtc')}
    folders = [fs.root]
    while folders:
        parent = folders.pop()
        for count, item in enumerate(fs.entries(parent), start=1):
            if parent in limited and count >= 1000:
                raise ValueError('X7 destination directory already has 1000 entries.')
            if item.short[:8].rstrip() in (b'.', b'..'):
                continue
            if targets.intersection({item.name.casefold(), fs.short_name(item.short).casefold()}):
                raise ValueError('Name already present on X7. Refusing to overwrite a pair.')
            if item.directory:
                folders.append(item.cluster)


@contextmanager
def _session(tools_dir, port, session, mode, progress):
    if not port or not port.strip():
        raise ValueError('An explicit Chromatic serial port is required.')
    b, f = _modules(tools_dir)
    session = Path(session)
    session.mkdir(parents=True, exist_ok=False, mode=0o700)
    receipt = session / 'report.json'
    r = dict(revision=REV, action=mode, session=str(session), status='starting', verified=False,
             sd_payload_writes_requested=mode == 'apply', exit_confirmed=False)
    b.state_file(receipt, r)
    progress(f'Private backups and journal in {session}')
    console = None
    try:
        try:
            console = b.Console(port, write=mode == 'apply')
            sd = b.SD(console)
            r.update(sd.backup_save(session, progress=lambda n, s: progress(
                f'SRAM capture {n}/2, sector {s}/256')))
            r['card'] = sd.initialize()
            r['status'] = 'connected'
            b.state_file(receipt, r)
            yield b, f, sd, r
            r['save_memory_after_sha256'] = sd.verify_save()
            r['status'] = 'success'
        except BaseException as exc:
            r.update(status='failed', error=str(exc),
                     uncertain_write=bool(console and console.uncertain))
            raise
        finally:
            if console is not None:
                try:
                    console.close()
                    r['exit_confirmed'] = True
                    r['verified'] = r['status'] == 'success' and mode != 'plan'
                except Exception as exc:
                    r['exit_error'] = str(exc)
                    if r['status'] == 'success':
                        r['status'] = 'exit-unconfirmed'
                        raise
    except Exception as exc:
        raise RuntimeError(f'{exc}. Stop and retain the session in {session}. '
                           'No automatic retry or rollback.') from exc
    finally:
        b.state_file(receipt, r)


def transfer(tools_dir: Path, port: str, session: Path, name: str, rom: bytes,
             save: bytes, *, apply=False, progress=print) -> dict:
    """Create a new pair in one upstream journal. Default plans without SD writes."""
    if type(apply) is not bool:
        raise ValueError('apply must be a boolean.')
    game = _game(name, rom, save)
    session = Path(session)
    files = game.files
    with _session(tools_dir, port, session, 'apply' if apply else 'plan', progress) as ctx:
        b, f, sd, r = ctx
        overlay = f.Overlay(sd)
        fs = f.Fat32(overlay)
        active = fs.read_file(ACTIVE)
        b.durable(session / 'active-sd-save-before.srm', active)
        r['active_sd_save_sha256'] = b.digest(active)
        if active != sd.backup[:32768]:
            raise ValueError('Active SD save differs from SRAM. Both have been preserved.')
        r['notes'] = game.notes
        _check_names(fs, name)
        for path, data in files:
            fs.create(path, data)
        fs.finish_plan()
        if any(fs.read_file(path) != data for path, data in files):
            raise ValueError('Pair preflight failed.')
        r['files'] = [dict(path=path, size=len(data), sha256=b.digest(data))
                      for path, data in files]
        journal = b.Journal(session)
        plan = journal.prepare(sd, overlay.changes(), r['files'])
        r.update(volume_audit=fs.audit_report, planned_sector_writes=len(plan['blocks']),
                 status='prepared', verified=False)
        b.state_file(session / 'report.json', r)
        if apply:
            journal.commit(sd, progress=lambda step, n, total: progress(f'{step} {n}/{total}'))
            checked = f.Fat32(f.Overlay(sd))
            if any(checked.read_file(path) != data for path, data in files):
                raise ValueError('Final ROM or save readback failed.')
            if checked.read_file(ACTIVE) != active:
                raise ValueError('Active save changed.')
    return r


def download(tools_dir: Path, port: str, session: Path, rom_path: str,
             save_path: str, *, progress=print) -> tuple[Path, Path]:
    """Read a matched SD pair twice. The session also captures current SRAM separately."""
    session = Path(session)
    name = PurePosixPath(rom_path).stem
    safe_name(name)
    if rom_path not in (f'Games/{name}.gb', f'Games/{name}.gbc') or save_path != f'GBCSYS/SAVE/{name}.srm':
        raise ValueError('Expected a matching pair under Games and GBCSYS/SAVE.')
    with _session(tools_dir, port, session, 'download', progress) as ctx:
        b, f, sd, r = ctx
        fs = f.Fat32(f.Overlay(sd))
        rom, save = fs.read_file(rom_path), fs.read_file(save_path)
        game = _game(name, rom, save)
        ext = game.info.ext
        r['notes'] = game.notes + ['Current X7 SRAM is backed up separately and may be newer.']
        checked = f.Fat32(f.Overlay(sd))
        if checked.read_file(rom_path) != rom or checked.read_file(save_path) != save:
            raise ValueError('Inconsistent SD readback.')
        result = (session / (name + ext), session / (name + '.sav'))
        r['files'] = []
        for src, target, data in zip((rom_path, save_path), result, (rom, save)):
            b.durable(target, data)
            if target.read_bytes() != data:
                raise ValueError('PC readback failed.')
            r['files'].append(dict(path=src, size=len(data), sha256=b.digest(data)))
    return result
