"""No physical port or raw disk access. Set PIXSEL_SHINY_TOOLS to the pinned tools folder."""
import binascii
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

import shiny
from test_core import fake_rom

TOOLS = os.environ.get('PIXSEL_SHINY_TOOLS')
TEST_PIN = '8bdb2c8ef5328663004a0299220f0118b7771ad31d073e80a9e0dccb3f6a1363'
NAME = 'Pixsel Verified 01'


def _rom(**params):
    rom = bytearray(fake_rom(**params))
    rom[512:] = bytes(range(256)) * ((len(rom) - 512) // 256)
    rom[0x14e:0x150] = bytes(2)
    rom[0x14e:0x150] = (sum(rom) & 65535).to_bytes(2, 'big')
    return bytes(rom)


class PreflightTests(unittest.TestCase):
    def test_reject_before_io(self):
        args = (None, 'FAKE', Path('unused'))
        with patch.object(shiny, '_modules', side_effect=AssertionError):
            for name, size, apply in [(NAME, 8192, False), ('../game', 32768, False),
                                      (NAME, 32768, 'False')]:
                with self.assertRaises(ValueError):
                    shiny.transfer(*args, name, _rom(), bytes(size), apply=apply)
            with self.assertRaises(ValueError):
                shiny.download(*args, 'Games/Foo.gb', 'GBCSYS/SAVE/Bar.srm')

    def test_pin_failure(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t)/'everdrive_bridge.py').write_text('raise AssertionError')
            with self.assertRaisesRegex(ValueError, 'Wrong Shiny Relay'):
                shiny._modules(t)

    def test_windows_publish_exclusive_and_state_update(self):
        def move(src, dst, replace):
            if not replace and dst.exists():
                raise FileExistsError
            src.replace(dst)
        with patch.object(shiny, '_win_move', side_effect=move), tempfile.TemporaryDirectory() as t:
            p = Path(t)/'state.json'
            shiny._win_publish(p, b'1')
            shiny._win_publish(p, b'2', replace=True)
            with self.assertRaises(FileExistsError):
                shiny._win_publish(p, b'3')
            self.assertEqual(p.read_bytes(), b'2')


def _card(d, f):
    # Add GBCSYS/SAVE directories beside Games on upstream's synthetic FAT32.
    def directory(first, entry, name, cluster):
        block = bytearray(d.read_sector(first))
        off = entry * 32
        block[off:off+11] = name.ljust(11, b' ')
        block[off+11] = 16
        struct.pack_into('<H', block, off+26, cluster)
        d.blocks[first] = bytes(block)
    directory(d.data, 1, b'GBCSYS', 4)
    directory(d.data+2, 0, b'SAVE', 5)
    for lba in (d.fat, d.fat+547):
        block = bytearray(d.blocks[lba])
        struct.pack_into('<II', block, 16, 0x0fffffff, 0x0fffffff)
        d.blocks[lba] = bytes(block)
    for lba in (2049, 2055):
        block = bytearray(d.blocks[lba])
        struct.pack_into('<II', block, 488, 69996, 6)
        d.blocks[lba] = bytes(block)

    # Synthetic bytes satisfying the unmodified upstream SRAM consistency tests.
    memory = bytearray(131072)
    memory[0x2598:0x259a] = b'AP'
    memory[0x2f2c:0x2f2f] = b'\1\1\xff'
    memory[0x3523] = (255 - sum(memory)) & 255
    _seed(d, f, shiny.ACTIVE, bytes(memory[:32768]))
    return memory


def _seed(d, f, path, data):
    ov = f.Overlay(d)
    fs = f.Fat32(ov)
    fs.create(path, data)
    fs.finish_plan()
    for lba, _, after, _ in ov.changes():
        d.blocks[lba] = after


class SimConsole:
    """In-process rpc endpoint. Real SD, overlay, FAT32, capture and journal code above it."""
    def __init__(self, disk, f):
        self.disk = disk
        self.memory = _card(disk, f)
        self.uncertain = self.closed = self.armed = False
        self.initialized = False
        self.submitted = 0

    def open(self, port, *, write):
        assert port == 'FAKE'
        self.write_capable = write
        self.armed = self.closed = False
        return self

    def close(self):
        self.closed = True

    def rpc(self, op, body=b''):
        if op == 1:
            return b'1'
        if op == 2:
            offset = 512 * int.from_bytes(body, 'little')
            return bytes(self.memory[offset:offset+512])
        if op == 3:
            self.initialized = True
            return b''
        if op == 5:
            assert self.write_capable and body == b'BACKUPDONE1!!'
            self.armed = True
            return b''
        assert op == 4 and self.initialized
        cmd, arg = body[0], int.from_bytes(body[1:5], 'big')
        if cmd in (0, 55): return b'\1'
        if cmd == 8: return b'\1\0\0\1\xaa'
        if cmd == 41: return b'\0'
        if cmd == 58: return b'\0\xc0\0\0\0'
        if cmd == 24:
            assert self.armed and len(body) == 520
            self.submitted += 1
            self.disk.write_sector(arg, body[6:-2])
            return b'\0\5'
        if cmd == 17:
            data = self.disk.read_sector(arg)
        elif cmd == 9:
            data = b'\x40' + bytes(8) + b'\x49' + bytes(6)
        elif cmd == 10:
            data = b'SYNTHETIC-CARD-1'
        else:
            raise AssertionError(cmd)
        return b'\0' + data + binascii.crc_hqx(data, 0).to_bytes(2, 'big')


@unittest.skipUnless(TOOLS, 'Set PIXSEL_SHINY_TOOLS for upstream integration')
class TransferTests(unittest.TestCase):
    def setUp(self):
        b, f = shiny._modules(TOOLS)
        with patch.dict(sys.modules, everdrive_bridge=b, everdrive_fat=f):
            fixture = shiny._pinned(TOOLS, 'test_everdrive', TEST_PIN)
        self.d, self.f = fixture.Disk(), f
        self.console = SimConsole(self.d, f)
        self.b = b
        b.Console = self.console.open
        modules = patch.object(shiny, '_modules', return_value=(b, f))
        modules.start()
        self.addCleanup(modules.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.rom, self.save = _rom(size_code=3), bytes(range(256))*128

    def put(self, apply=False):
        return shiny.transfer(TOOLS, 'FAKE', self.out/'transfer', NAME, self.rom, self.save,
                              apply=apply, progress=lambda s: None)

    def test_original_via_pc_to_x7_and_back(self):
        import chroma, test_chroma, core, hashlib
        reply, rom, ram = test_chroma.sample()
        mark = hashlib.sha256(test_chroma._FAKE_MARK).hexdigest()
        with patch.object(chroma, '_HEADER_MARK_SHA256', mark), patch.object(chroma.time, 'sleep'), \
             patch.object(chroma, '_open_port', return_value=test_chroma.Wire(reply)):
            pc_rom, pc_save = chroma.backup('FAKE', self.out/'Original', lambda s: None)
        game = core.load_game(pc_rom, pc_save)
        result = shiny.transfer(TOOLS, 'FAKE', self.out/'Send', game.name, game.rom, game.save,
                                apply=True, progress=lambda s: None)
        self.assertTrue(result['verified'] and result['exit_confirmed'])
        paths = [entry['path'] for entry in result['files']]
        returned = shiny.download(TOOLS, 'FAKE', self.out/'Read', *paths, progress=lambda s: None)
        self.assertEqual(tuple(p.read_bytes() for p in returned), (rom, ram))
        self.assertTrue(pc_rom.with_suffix('.rtc').exists())
        self.assertEqual(len(paths), 2)

    def test_plan_creates_journal_without_arming(self):
        r = self.put()
        self.assertGreater(r['planned_sector_writes'], (len(self.rom) + len(self.save)) // 512)
        self.assertFalse(r['verified'] or self.console.armed or self.d.writes)
        self.assertTrue((self.out/'transfer'/'plan.json').is_file())

    def test_upstream_journal_apply_readback_download(self):
        ext = '.gbc'
        if os.environ.get('PIXSEL_SHINY_FULL') == '1':
            self.rom = _rom(size_code=8, mapper=0x1b, ram_code=3, cgb=False)
            ext = '.gb'
        r = self.put(True)
        self.assertTrue(r['exit_confirmed'] and r['verified'])
        self.assertEqual(len(self.d.writes), r['planned_sector_writes'])
        before = list(self.d.writes)
        paths = shiny.download(TOOLS, 'FAKE', self.out/'copy', f'Games/{NAME}{ext}',
                               f'GBCSYS/SAVE/{NAME}.srm', progress=lambda s: None)
        self.assertEqual([p.read_bytes() for p in paths], [self.rom, self.save])
        self.assertEqual(before, self.d.writes)
        self.assertTrue(self.console.closed)

    def test_second_name_collision_before_any_writes(self):
        _seed(self.d, self.f, f'GBCSYS/SAVE/{NAME}.srm', b'keep')
        with self.assertRaisesRegex(RuntimeError, 'overwrite'):
            self.put(True)
        self.assertFalse(self.console.armed or self.d.writes)

    def test_sram_guard_before_sd(self):
        self.console.memory[0x2598] = 0
        with self.assertRaisesRegex(RuntimeError, 'adventure'):
            self.put(True)
        self.assertFalse(self.console.initialized or self.d.writes)

    def test_active_sd_mismatch_preserved(self):
        self.console.memory[100] = 3
        with self.assertRaisesRegex(RuntimeError, 'differs from SRAM'):
            self.put(True)
        self.assertFalse(self.console.armed or self.d.writes)
        self.assertTrue((self.out/'transfer'/'active-sd-save-before.srm').exists())

    def test_torn_sector_never_retried(self):
        self.d.cut = 3
        with self.assertRaisesRegex(RuntimeError, 'unknown'):
            self.put(True)
        self.assertEqual(self.console.submitted, 4)
        output = self.out/'transfer'
        self.assertTrue(json.loads((output/'report.json').read_text())['uncertain_write'])
        self.assertEqual(json.loads((output/'write-state.json').read_text())['inflight'], 3)

    def test_other_rom_extension_shares_save_namespace(self):
        _seed(self.d, self.f, f'Games/{NAME.upper()}.gb', b'keep')
        with self.assertRaisesRegex(RuntimeError, 'already present'):
            self.put(True)
        self.assertFalse(self.console.armed or self.d.writes)

    def test_same_session_can_never_be_reused(self):
        self.put()
        with self.assertRaises(FileExistsError):
            self.put(True)
        self.assertFalse(self.d.writes)

    def test_changed_save_detected_after_journal_commit(self):
        def commit(journal, *args, **kwargs):
            original(journal, *args, **kwargs)
            fs = self.f.Fat32(self.f.Overlay(self.d))
            save = fs.resolve(f'GBCSYS/SAVE/{NAME}.srm')
            lba = next(iter(fs.sectors_for(save.cluster)))
            self.d.blocks[lba] = bytes(512)
        original = self.b.Journal.commit
        with patch.object(self.b.Journal, 'commit', commit):
            with self.assertRaisesRegex(RuntimeError, 'readback failed'):
                self.put(True)
        report = json.loads((self.out/'transfer'/'report.json').read_text())
        self.assertFalse(report['verified'])
        self.assertEqual(report['status'], 'failed')

    def test_unconfirmed_exit_is_not_success(self):
        with patch.object(self.console, 'close', side_effect=RuntimeError('USB dropped')):
            with self.assertRaisesRegex(RuntimeError, 'USB dropped'):
                self.put(True)
        report = json.loads((self.out/'transfer'/'report.json').read_text())
        self.assertFalse(report['verified'] or report['exit_confirmed'])
        self.assertEqual(report['status'], 'exit-unconfirmed')
