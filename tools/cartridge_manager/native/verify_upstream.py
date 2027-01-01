#!/usr/bin/env python3
"""Run the pinned Shiny Relay X7 C controller on disposable FAT32 images.

Usage: python3 native/verify_upstream.py /path/to/shinyrelay
Requires a GNU C11 compiler and OpenSSL libcrypto development headers.
No physical media, serial ports or network services are opened by these tests.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
REV = 'f38b41dc689741e7a51eb4917077999e754c0600'
FILES = {
    # Pinned upstream file hashes after CRLF-to-LF normalization.
    'mcu/components/fatfs/diskio/diskio_impl.h': 'b14ddbcedfe06e0668f8040eaec993c5ea076d71dbd30aaf53cd8485c93036bf',
    'mcu/components/fatfs/src/diskio.h': '60beaaca712a9d5126f41362fa68ce7f30e26e115b310a20d79e5639b6fcc3b5',
    'mcu/components/fatfs/src/ff.c': '788d8d683908fb6bac5ca71a24ef93296397424851c99e3796221a09c38a8a60',
    'mcu/components/fatfs/src/ff.h': '90d3efa38c24078651702dd5997ac022ddef127f336f25b9aac1eafcdbb660fc',
    'mcu/components/fatfs/src/ffconf.h': 'fbd96426df6612ee0cd125f34b741c8a1c602a5b1ebbc433f18dc90cfaa7e0b0',
    'mcu/components/fatfs/src/ffunicode.c': 'f2e03e97fccd9d7b0614b48ee02b7e49fb21c5196d3ff77ba5d8e4558a064d5d',
    'mcu/components/nw/cartflash/cf_esp.h': '7d4d68956b0761b692ec1b991a6ad404af6d504910eacbb7855df346f23c097e',
    'mcu/components/nw/cartflash/cf_fota.h': 'dc1257c386fb181f07a493857d079a35178f6a9d2cb7029cea88cfbb29725565',
    'mcu/components/nw/cartflash/cf_lib.h': '943fd0bab67c81aed92e8f892c8c05bf64b97890d04a1167ac16fd73832bf64d',
    'mcu/components/nw/cartflash/cf_proto.h': 'b59f2e49fabdac0bd39d1be02636c1fd0e3a8eb8bc4123c93f07a42dcff6af3f',
    'mcu/components/nw/cartflash/cf_rc_dev.h': '6a4b543f33c46b8c9ad3a0a9cc73f15339ddc0a5ef84d75baa5a2fa85e0ece7b',
    'mcu/components/nw/cartflash/cf_sha256.c': 'd4e5b7c66c63aae33d41720fef3c167841c1ebda04c5d6b774550f848293a1c4',
    'mcu/components/nw/cartflash/cf_sha256.h': 'd2eac6e43c73b8ba894ec289f013fb2f5e332dcc3a0c8837fd86ece22a875dcc',
    'mcu/components/nw/cartflash/cf_x7.c': '7caa32a8fc49e184b49d62b34d8c73035aa9f6f862b63bcb234690d91fc07b7b',
    'mcu/components/nw/cartflash/cf_x7.h': '0e5afcc103fe4174e128bb98af12a128dd309b6bc00ac99ebe1db8a448709fb8',
    'mcu/components/nw/cartflash/cf_x7_fs.c': 'a2b75e26ff259a85684569578d2f7c25c879719c15cbf93468c60573becb287a',
    'mcu/components/nw/cartflash/cf_x7_fs.h': 'f88b59834b76c883422e7a6d8ac3a5e3d72bb9b098b81575a00bb69207c5d1e4',
    'mcu/components/nw/cartflash/host/cf_x7_runtime_test.c': '11e8bce8a12db837d26d3e3d29b17f88dae4f5e037cfdd6f951bf59936c22a7a',
    'mcu/components/nw/cartflash/host/x7stub/esp_err.h': '81612f1af3bf9eeda9d2547cb03d9485668435eca027c1440b1adbf2dbdf0c3b',
    'mcu/components/nw/cartflash/host/x7stub/freertos/FreeRTOS.h': 'b968450a40decdebe5914c8d5bd1e94bd76f0d3e83caeb7d96d97bd3ef5b6aa1',
    'mcu/components/nw/cartflash/host/x7stub/freertos/queue.h': 'edeb6deb3aea65d6e047d8e9183cc1f5e56763eb917bf068802c9c32a323ed46',
    'mcu/components/nw/cartflash/host/x7stub/freertos/task.h': '1bc53b929bbb67a2b2d916f9eb301d8a49389c5a713289c593a63790df694284',
    'mcu/components/nw/cartflash/host/x7stub/mbedtls/base64.h': 'd3d817988d300614c34acc95dea43fb0c5908ab6e694cb2bed7fbb84966cb64f',
    'mcu/components/nw/cartflash/host/x7stub/nvs.h': 'caaef7fdcec5bb6152805bdd11feb188730f4f89c99c34f1417926d798bca32a',
    'mcu/components/nw/cartflash/host/x7stub/sdkconfig.h': 'faed98a15f172f082f3adcb109929b174db1451911bed88c223d038bfa3a192f',
    'mcu/components/nw/nw_dev.h': '15c27d92ae169313fca977f3d4c482891ca1338c9a70efe128ea038bc3f00ef4',
    'mcu/components/nw/nw_esp.h': 'edd3f387bfbab35df7327cae9cb38e8e46281c0d2b8f91e4adf85be240ead815',
    'mcu/components/nw/nw_proto.h': '07e0cf196598164f489095707aaac246ce83ed881c5de9fd3c43f07dc12465c2',
    'mcu/components/sdcard/host/stub/freertos/semphr.h': 'b3adf106d95b8934f690943f2921308b90be5b766c4c8ba250c792de56400201',
    'mcu/components/sdcard/host/stub/sdkconfig.h': '930fe87b1f5ddec9ae1265237f126780400ce696d39140718f7a35e52d13c09c',
    'tools/everdrive_fat.py': '839edd3a7ed9d3b417e7c1decf31af07b9a278492f026ec72ffddcc8463332d5',
    'tools/test_everdrive.py': '8bdb2c8ef5328663004a0299220f0118b7771ad31d073e80a9e0dccb3f6a1363',
    'tools/test_x7_destination.py': 'ec8067cdf817ce94c55d0a04d17abd61ccc5b6ef4caa7a019709828f729c3688',
}
CALL = 'X7_Save("Runtime test.gbc", payload_size, 0, 0, crc, sha)'
PAIR = 'X7_Save("Pixsel Test Game.gbc", payload_size - 32768, 32768, 0, crc, sha)'
ADAPTER = 'pixsel_x7_install("Pixsel Test Game.gbc", payload_size - 32768, 32768, crc, sha)'
MODES = ('ok', 'torn', 'backup-diff', 'hash-diff', 'readback-diff', 'exit-lost', 'log-corrupt')


def stage(source, target):
    """Compile only the allowlisted inputs, independently of checkout contents."""
    for name, expected in FILES.items():
        data = (source / name).read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f'Wrong upstream file {name}. Expected Shiny Relay {REV}.')
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


def definitions(path, name, namespace):
    # Extract only the disk helpers. No serial modules, pyfatfs or test discovery.
    tree = ast.parse(path.read_bytes(), filename=str(path))
    tree.body = [item for item in tree.body if getattr(item, 'name', None) == name]
    if len(tree.body) != 1:
        raise RuntimeError(f'Expected one {name} in {path}')
    exec(compile(tree, str(path), 'exec'), namespace)


def fixtures(root):
    tools = root / 'tools'
    path = tools / 'everdrive_fat.py'
    mod = types.ModuleType('_pixsel_x7_fat')
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(path.read_bytes(), str(path), 'exec'), vars(mod))
    finally:
        del sys.modules[mod.__name__]
    namespace = dict(struct=struct, Fat32=mod.Fat32, Overlay=mod.Overlay,
                     UnknownWrite=RuntimeError)
    definitions(tools / 'test_everdrive.py', 'Disk', namespace)
    definitions(tools / 'test_x7_destination.py', 'fixture', namespace)
    data = namespace['fixture']().image()
    data.extend(bytes(-len(data) % (1024 * 512)))
    return bytes(data), mod


def build_native(root, output, *, call=None, extra_sources=(), includes=()):
    base = root / 'mcu/components'
    nw = base / 'nw'
    cf = nw / 'cartflash'
    host = cf / 'host'
    fat = base / 'fatfs/src'
    runtime = host / 'cf_x7_runtime_test.c'
    dirs = [host / 'x7stub', base / 'sdcard/host/stub', fat,
            base / 'fatfs/diskio', cf, nw]
    if call:
        # All adjustments are to the test driver. The controller, planner,
        # firmware FatFs, transport and mock storage implementations stay intact.
        source = runtime.read_text(encoding='utf8')
        if source.count(CALL) != 1:
            raise RuntimeError('Unexpected runtime test entry point')
        source = source.replace(CALL, call)
        if call == ADAPTER:
            # Rejection must occur before the first bridge operation. These
            # modes use the real Pixsel preflight and the host's own counters.
            guard = 'if (!strcmp(mode, "ok"))'
            if source.count(guard) != 1:
                raise RuntimeError('Unexpected runtime test success branch')
            source = source.replace(guard, '''
    if (!strncmp(mode, "reject-", 7))
    {
        assert(err && !starts && !sd_calls && !writes && !exits && !reads);
        assert(!X7_RecoveryPending());
    }
    else ''' + guard)
        for h in includes:
            dirs.append(h.parent)
            source = f'#include "{h.name}"\n' + source
        runtime = output.with_suffix('.c')
        runtime.write_text(source, encoding='utf8')
    files = [runtime, cf / 'cf_x7.c', cf / 'cf_x7_fs.c', cf / 'cf_sha256.c',
             fat / 'ff.c', fat / 'ffunicode.c', *extra_sources]
    subprocess.run([os.getenv('CC', 'cc'), '-std=gnu11', '-O1', '-Wall', '-Wextra',
                    '-Wno-unused-parameter', '-Wno-sign-compare',
                    *['-I' + str(d) for d in dirs], *files, '-o', output, '-lcrypto'],
                   cwd=output.parent, check=True, timeout=120)


def check_files(fat, image, expected):
    class Card:
        sectors = len(image) // 512

        @staticmethod
        def read_sector(lba):
            return image[lba * 512:(lba + 1) * 512]

    # Separate Python FAT reader, independent of the C logic that wrote the disk.
    disk = fat.Fat32(fat.Overlay(Card()))
    original = {'Games/Existing.gbc': b'original game' * 100,
                'GBCSYS/SAVE/Existing.srm': b'newest adventure' * 2000}
    for name, data in {**original, **expected}.items():
        if disk.read_file(name) != data:
            raise ValueError(f'Incorrect saved bytes for {name}')


def run_case(exe, image, fat, rom, save, mode='ok', previous=None):
    disk = exe.parent / 'card.img'
    payload = exe.parent / 'staged.bin'
    disk.write_bytes(image)
    payload.write_bytes(rom + save)
    result = subprocess.run([exe, disk, payload, mode], cwd=exe.parent, timeout=120,
                            capture_output=True, text=True,
                            env={k: v for k, v in os.environ.items() if k != 'X7_EXPORT'})
    if result.returncode:
        raise RuntimeError(f'{exe.name} {mode}: {result.stdout} {result.stderr}')
    print(f'{exe.name} {mode} [{len(rom)} + {len(save)}] {result.stdout.strip()}')
    unchanged = mode.startswith('reject-') or mode in ('backup-diff', 'hash-diff', 'log-corrupt')
    if unchanged and disk.read_bytes() != image:
        raise RuntimeError(f'Unexpected disk modification after {mode}')
    if mode != 'ok':
        return None
    actual = disk.read_bytes()
    expected = {} if previous is None else dict(previous)
    if save:
        stem = 'Pixsel Test Game' + (' (1)' if previous else '')
        expected[f'Games/{stem}.gbc'] = rom
        expected[f'GBCSYS/SAVE/{stem}.srm'] = save
    else:
        expected['Games/Runtime test.gbc'] = rom
    check_files(fat, actual, expected)
    return actual, expected


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('checkout', type=Path, help=f'Shiny Relay checkout at {REV}')
    cli.add_argument('--stock-only', action='store_true', help='Skip the Pixsel adapter')
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(prefix='pixsel-native-') as tmp:
        work = Path(tmp).resolve()
        root = work / 'pinned'
        stage(args.checkout.resolve(), root)
        image, fat = fixtures(root)
        print(f'Verified {len(FILES)} Shiny Relay files from {REV}', flush=True)
        exe = work / 'upstream'
        build_native(root, exe)
        for mode in MODES:
            run_case(exe, image, fat, bytes(range(256)) * 512, b'', mode)
        exe = work / 'upstream-pair'
        build_native(root, exe, call=PAIR)
        save = bytes(range(255, -1, -1)) * 128
        run_case(exe, image, fat, bytes(range(256)) * 128, save)
        if not args.stock_only:
            sys.path.insert(0, str(HERE.parent))
            from test_core import fake_rom
            exe = work / 'pixsel'
            build_native(root, exe, call=ADAPTER, includes=[HERE / 'pixsel_x7.h'],
                         extra_sources=[HERE / 'pixsel_x7.c'])
            rom = fake_rom(size_code=0, mapper=0x13, ram_code=3, cgb=True)
            first, previous = run_case(exe, image, fat, rom, save)
            for mode in MODES[1:]:
                run_case(exe, image, fat, rom, save, mode)
            bad_header = bytearray(rom)
            bad_header[0x14d] ^= 1
            for mode, invalid in [('header', bytes(bad_header)),
                                  ('mapper', fake_rom(mapper=0x22)),
                                  ('save-size', fake_rom(ram_code=2)),
                                  ('extension', fake_rom(cgb=False))]:
                run_case(exe, image, fat, invalid, save, 'reject-' + mode)
            large = fake_rom(size_code=6, mapper=0x13, ram_code=3, cgb=True)
            run_case(exe, first, fat, large, save[::-1], previous=previous)
    print('PASS. Simulated FAT32 only. No physical X7, SD or Chromatic tested.')


if __name__ == '__main__':
    main()
