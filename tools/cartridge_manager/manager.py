#!/usr/bin/env python3
"""Pixsel OS Cartridge Manager • X7. Interactive Windows launcher and scriptable CLI."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import core

BASE = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "PixselStudios" / "CartridgeManager"
TITLE = "PIXSEL OS    /    CARTRIDGE MANAGER    /    GB X7    /    R92"

def choose(label, types=None):
    print(label)
    try:
        from tkinter import Tk, filedialog
        win = Tk()
        win.withdraw()
        try:
            win.attributes('-topmost', True)
            if types:
                value = filedialog.askopenfilename(title=label, parent=win, filetypes=types)
            else:
                value = filedialog.askdirectory(title=label, parent=win, mustexist=True)
        finally:
            win.destroy()
    except (ImportError, RuntimeError, OSError):
        value = input('Paste the path or drag it into this window, then press Enter: ').strip().strip('"')
    except Exception as exc:
        if type(exc).__name__ != 'TclError':
            raise
        value = input('Path: ').strip().strip('"')
    if not value:
        raise ValueError('Selection cancelled.')
    return Path(value)

ROMS = [('Game Boy / Game Boy Color', '*.gb *.gbc')]
SAVES = [('Raw save RAM', '*.sav *.srm')]

def preview(game):
    print(f'\n{game.name}   /   {game.info.mapper}')
    for dest, data in game.files:
        print(f'  {dest}   {len(data):,} bytes\n  SHA-256  {core.digest(data)}')
    for note in game.notes:
        print('  CHECK  ' + note)

def _show(folder, receipt):
    print(f'Verified {len(receipt["files"])} file(s).\nPC folder  {folder}')
    for note in receipt.get('notes', []):
        print(note)
    if sys.platform == "win32" and sys.stdin.isatty():
        try:
            os.startfile(str(folder))
        except OSError:
            print('Open the PC folder manually to see the result.')

def to_card(game, root, base, *, apply=False, ask=False):
    preview(game)
    entries = core.plan(root, game)
    print('Card root  ' + str(Path(root).absolute()))
    if ask:
        print('Use a spare card or one you have backed up. Close all other card tools.')
        apply = input('Type COPY to create these new files, or Enter to cancel: ').strip() == 'COPY'
    if not apply:
        print('Preview only. No files written.')
        return
    folder = core.session_path(base, 'Copy')
    result = core.install(root, game, folder)
    _show(folder, result)
    print('Eject the card safely. For a fresh readback, reinsert it and use Verify.')
    return entries[0][0]

def from_card(root, rom, base):
    folder = core.session_path(base, 'Backup')
    result = core.export_game(root, rom, folder)
    _show(folder, result)
    return folder

def verify(root, receipt):
    root, games, saves = core.card(root)
    doc = json.loads(core.read(receipt, 65536))
    items = doc.get('files')
    if (doc.get('schema') != 'pixsel.x7/1' or doc.get('action') != 'install'
            or not isinstance(items, list) or len(items) not in (1, 2)):
        raise ValueError('Choose the verified.json from a previous Copy folder.')
    first = None
    for index, row in enumerate(items):
        filename = Path(row['path'].replace('\\','/')).name
        stem = core.safe_name(Path(filename).stem)
        if index == 0:
            if Path(filename).suffix not in ('.gb', '.gbc'):
                raise ValueError('Bad ROM entry.')
            first = stem
        elif filename != first + '.srm':
            raise ValueError('Mismatched save entry.')
        path = (games if index == 0 else saves) / filename
        data = core.read(path, 8 * core.MiB if index == 0 else 131072)
        if len(data) != row['size'] or core.digest(data) != row['sha256']:
            raise ValueError(f'{filename} differs from the original copy. Playing can change the save.')
        print('Matched  ' + filename)
    print('All files match this PC receipt.')

def receive(port, base):
    import chroma
    folder = core.session_path(base, 'Original')
    rom, save = chroma.backup(port, folder)
    files = [rom] + ([save] if save else [])
    clock = rom.with_suffix('.rtc')
    if clock.exists():
        files.append(clock)
    report = core._report('original', [(p.name, core.read(p, 8*core.MiB)) for p in files])
    core._receipt(folder/'verified.json', report)
    _show(folder, report)
    return rom, save

def self_test():
    from test_core import fake_rom
    with tempfile.TemporaryDirectory(prefix='pixsel-check-') as tmp:
        base = Path(tmp)
        root = base / 'Virtual card'
        (root/'GBCSYS'/'SAVE').mkdir(parents=True)
        rom, sav = base/'Demo.gbc', base/'Demo.sav'
        rom.write_bytes(fake_rom(6))
        sav.write_bytes(bytes(range(256))*128)
        game = core.load_game(rom, sav)
        core.install(root, game, base/'Receipt')
        verify(root, base/'Receipt'/'verified.json')
        core.export_game(root, root/game.files[0][0], base/'Backup')
        for dest, data in game.files:
            if (base/'Backup'/Path(dest).name).read_bytes() != data:
                raise ValueError('Round trip failed.')
        try:
            core.install(root, game, base/'Duplicate')
        except FileExistsError:
            pass
        else:
            raise ValueError('Duplicate name accepted.')
    print('PASS  |  2 MiB ROM and 32 KiB save round trip. Duplicate refused.')
    print('Temporary files only. No physical cartridge, console or SD card accessed.')

def _game_prompt():
    rom = choose('Choose the backed-up ROM', ROMS)
    info = core.inspect_rom(core.read(rom, 8*core.MiB))
    save = None
    if info.ram:
        matches = [p for p in rom.parent.iterdir() if p.stem.casefold() == rom.stem.casefold()
                   and p.suffix.casefold() in ('.srm', '.sav')]
        if len(matches) == 1:
            save = matches[0]
            print('Matched save  ' + str(save))
            answer = input('Press Enter to include it, or type ROM ONLY: ').strip()
            if answer not in ('','ROM ONLY'):
                raise ValueError('Selection cancelled.')
            if answer == 'ROM ONLY':
                save = None
        elif input('Press Enter to choose the matching save, or type ROM ONLY: ').strip() != 'ROM ONLY':
            save = choose('Choose the raw save with the same base name', SAVES)
    return rom, save

def interactive(base):
    print('\n' + TITLE)
    print('Keep your originals. This tool creates new copies and never replaces a save.')
    while True:
        print('\n  1   Run offline check\n  2   Copy a game and save to X7 microSD')
        print('  3   Back up an X7 game and save to PC\n  4   Verify an earlier copy after reinserting the card')
        print('  5   Original cartridge backup over USB  [compatible custom firmware only]')
        print('  Q   Quit')
        try:
            choice = input('\nChoose an option: ').strip().lower()
            if choice == 'q':
                return
            if choice == '1':
                self_test()
            elif choice in ('2', '5'):
                if choice == '5':
                    print('Requires ChroMagician protocol 2 and Player 1. Stock firmware is unsupported.')
                    print('Use a supported original cartridge only. Finish saving and enable USB transfers.')
                    print('Opening a port may restart the console. Do not insert an X7 or Kaico here.')
                    if input('Type BACKUP to continue: ').strip() != 'BACKUP':
                        continue
                    rom, save = receive(input('Chromatic port, e.g. COM7: ').strip(), base)
                    if input('Copy this backup to an X7 card in a PC reader? [y/N] ').lower() != 'y':
                        continue
                else:
                    rom, save = _game_prompt()
                game = core.load_game(rom, save)
                custom = input(f'Game name [Enter for {game.name}]: ').strip()
                if custom:
                    game = core.Game(custom, game.rom, game.save, game.info)
                root = choose('Choose the X7 card root containing GBCSYS')
                to_card(game, root, base, ask=True)
            elif choice == '3':
                print('Use the X7 menu to finish saving before powering off. Only stored files are copied.')
                root = choose('Choose the X7 card root containing GBCSYS')
                from_card(root, choose('Select a game on the X7 card', ROMS), base)
            elif choice == '4':
                root = choose('Choose the X7 card root containing GBCSYS')
                verify(root, choose('Choose verified.json from the Copy folder on the PC', [('Receipt','*.json')]))
        except (OSError, ValueError, ImportError, RuntimeError, KeyError, TypeError, AttributeError) as exc:
            print('\nStopped. ' + str(exc))

def cli(args=None):
    p = argparse.ArgumentParser(description=TITLE)
    p.add_argument('--output', type=Path, default=BASE, help='Parent folder on PC for fresh backups and receipts')
    sub = p.add_subparsers(dest='action')
    sub.add_parser('self-test')
    for cmd in ['copy', 'backup', 'verify', 'original', 'bridge-put', 'bridge-get']:
        sp = sub.add_parser(cmd)
        if cmd in ('copy','backup','verify'):
            sp.add_argument('root', type=Path)
        if cmd == 'verify':
            sp.add_argument('receipt', type=Path)
        if cmd in ('copy','backup','bridge-put'):
            sp.add_argument('rom',type=Path)
        if cmd in ('copy','bridge-put'):
            sp.add_argument('--save',type=Path, required=cmd=='bridge-put')
            sp.add_argument('--name')
            sp.add_argument('--apply', action='store_true', help='Explicitly create new files')
        if cmd in ('original','bridge-put','bridge-get'):
            sp.add_argument('--port',required=True)
            sp.add_argument('--confirm-device',required=True,choices=['ORIGINAL' if cmd=='original' else 'SHINY-X7'],
                            help='USB commands can restart the cartridge. Requires matching firmware.')
        if cmd.startswith('bridge'):
            sp.add_argument('--tools',type=Path,required=True,help='Pinned Shiny Relay tools directory')
        if cmd == 'bridge-get':
            sp.add_argument('filename',help='Game filename in Games, e.g. My Game 012345.gb')
    a = p.parse_args(args)
    if a.action is None:
        return interactive(a.output)
    if a.action == 'self-test':
        return self_test()
    if a.action == 'copy':
        to_card(core.load_game(a.rom, a.save, a.name), a.root, a.output, apply=a.apply)
    elif a.action == 'backup':
        from_card(a.root, a.rom, a.output)
    elif a.action == 'verify':
        verify(a.root, a.receipt)
    elif a.action == 'original':
        receive(a.port, a.output)
    else:
        import shiny
        folder = core.session_path(a.output, 'Shiny')
        if a.action == 'bridge-get':
            rom = 'Games/' + a.filename
            save = 'GBCSYS/SAVE/' + Path(a.filename).stem + '.srm'
            print(shiny.download(a.tools, a.port, folder, rom, save))
        else:
            game = core.load_game(a.rom, a.save, a.name)
            preview(game)
            result = shiny.transfer(a.tools, a.port, folder, game.name, game.rom, game.save, apply=a.apply)
            print('VERIFIED' if result['verified'] else 'PLANNED ONLY', folder)

if __name__ == '__main__':
    try:
        cli()
    except (KeyboardInterrupt, EOFError):
        sys.exit('Stopped. If interrupted during a copy, keep the source and check the card.')
    except Exception as exc:
        sys.exit(f'Stopped. {exc}')
