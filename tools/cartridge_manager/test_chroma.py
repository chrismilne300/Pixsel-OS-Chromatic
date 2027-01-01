"""Synthetic ChroMagician USB tests. No hardware, pyserial or game files needed."""

import base64
from contextlib import ExitStack
import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import zlib

import chroma


_FAKE_MARK = bytes.fromhex('ceed6666') + bytes(range(44))


class Wire:
    def __init__(self, response):
        self.stream = BytesIO(response)
        self.sent = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.closed = True

    def read(self, size):
        return self.stream.read(min(size, 271))

    def reset_input_buffer(self):
        pass

    def write(self, data):
        self.sent.append(data)
        return len(data)


def sample(mapper=0x10, colour=True, ram_code=3, clock=0x00001043, bad=None):
    """Build a made-up protocol exchange, including binary newlines and marker text."""
    title = b"../FAKE GAME"
    rom = bytearray(range(256)) * 128
    rom[0x104:0x134] = _FAKE_MARK
    rom[0x134:0x144] = title.ljust(16, b"\0")
    rom[0x143] = 128 if colour else 0
    rom[0x147:0x14a] = bytes([mapper, 0, ram_code])
    rom[0x14d:0x150] = bytes(3)
    checksum = 0
    for b in rom[0x134:0x14d]:
        checksum = (checksum - b - 1) & 0xff
    rom[0x14d] = checksum
    rom[0x14e:0x150] = (sum(rom) & 0xffff).to_bytes(2, "big")
    if bad is not None:
        rom[bad] ^= 1
    size = 512 if mapper in (5, 6) else [0, 2048, 8192, 32768, 131072, 65536][ram_code]
    mem = (b"\r\nPCBACKUP FAIL error=test\x00\xff" * 5500)[:size]
    buf = bytearray(b"Boot log\nignored prompt> ")

    def emit(s):
        buf.extend(("PCBACKUP " + s + "\r\n").encode("ascii"))

    emit(f"INFO protocol=2 transport=usb-bulk title={title.hex()} type={mapper:02X} "
         f"color={int(colour)} rom={len(rom)} sav={size} rtc={int(clock is not None)}")

    def frame(kind, data):
        emit(f"BEGIN kind={kind} size={len(data)}")
        logical = data
        if kind == "rtc":
            encoded = base64.b64encode(data).decode("ascii")
            emit(f"DATA kind=rtc seq=0 size=4 crc={zlib.crc32(data):08x} data={encoded}")
        else:
            buf.extend(data)
            if kind == "sav" and mapper in (5, 6):
                buf.extend(b"Z" * 512)
                logical = bytes(v & 0xf for v in data)
        emit(f"END kind={kind} size={len(logical)} crc={zlib.crc32(logical):08x}")
        return logical

    frame("rom", rom)
    if mem:
        mem = frame("sav", mem)
    if clock is not None:
        frame("rtc", clock.to_bytes(4, "little"))
    emit("PASS error=ESP_OK")
    return bytes(buf), bytes(rom), mem


class BackupTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(TemporaryDirectory()))
        self.output = self.root / "fresh"
        stack.enter_context(patch.object(chroma.time, "sleep"))
        # Synthetic header mark only. The production digest is left intact on disk.
        stack.enter_context(patch.object(chroma, "_HEADER_MARK_SHA256",
                                        hashlib.sha256(_FAKE_MARK).hexdigest()))

    def receive(self, reply):
        self.link = Wire(reply)
        with patch.object(chroma, "_open_port", return_value=self.link):
            return chroma.backup("COM7", self.output, lambda msg: None)

    def rejected(self, reply):
        with self.assertRaises(chroma.BackupError):
            self.receive(reply)
        self.assertTrue(self.link.closed)
        self.assertFalse(self.output.exists())

    def test_colour_save_clock_and_request_allowlist(self):
        reply, rom, save = sample()
        game, sav = self.receive(reply)
        self.assertEqual(game.parent, self.output)
        self.assertEqual(game.suffix, ".gbc")
        self.assertEqual(game.read_bytes(), rom)
        self.assertEqual(sav, game.with_suffix(".sav"))
        self.assertEqual(sav.read_bytes(), save)
        self.assertEqual(game.with_suffix(".rtc").read_bytes(), b"C\x10\0\0")
        self.assertEqual(self.link.sent, [b"\r\n", b"pcbackup --rom --sav\r\n"])
        self.assertTrue(self.link.closed)
        self.assertEqual(list(self.root.iterdir()), [self.output])

    def test_mbc2_strips_usb_padding_and_high_nibbles(self):
        reply, rom, save = sample(6, False, 0, None)
        game, sav = self.receive(reply)
        self.assertEqual(game.suffix, ".gb")
        self.assertEqual(game.read_bytes(), rom)
        self.assertEqual(sav.read_bytes(), save)
        self.assertEqual(len(save), 512)
        self.assertLess(max(save), 16)

    def test_no_ram_cart(self):
        reply, rom, _ = sample(0, False, 0, None)
        game, sav = self.receive(reply)
        self.assertIsNone(sav)
        self.assertEqual(game.read_bytes(), rom)
        self.assertEqual(list(self.output.iterdir()), [game])

    def test_clock_only(self):
        game, sav = self.receive(sample(15, True, 0)[0])
        self.assertIsNone(sav)
        self.assertEqual(game.with_suffix(".rtc").stat().st_size, 4)

    def test_ram_sizes(self):
        for code, size in enumerate((2048, 8192, 32768, 131072, 65536), 1):
            with self.subTest(size=size):
                self.output = self.root / str(size)
                reply, _, data = sample(0x1b, True, code, None)
                _, sav = self.receive(reply)
                self.assertEqual(sav.stat().st_size, size)
                self.assertEqual(sav.read_bytes(), data)

    def test_bad_header_or_checksum_with_valid_transfer_crc(self):
        for address in (0x104, 0x14d, 0x313):
            with self.subTest(address=address):
                self.rejected(sample(bad=address)[0])

    def test_device_rejections_and_missing_data(self):
        reply = sample()[0]
        for before, after in [
            (b"protocol=2", b"protocol=1"),
            (b"usb-bulk", b"unknown"),
            (b"rtc=1", b"rtc=1 rtc=1"),
            (b"type=10", b"type=FE"),
            (b"rom=32768", b"rom=4294967295"),
            (b"BEGIN kind=sav", b"BEGIN kind=rom"),
            (b"BEGIN kind=sav", b"PASS error=ESP_OK"),
            (b"END kind=sav size=32768", b"END kind=sav size=4096"),
            (b"END kind=rom size=32768 crc=", b"END kind=rom size=32768 crc=BADZ"),
            (b"PCBACKUP FAIL error=test", b"PCBACKUP FAIL error=oops"),
            (b"DATA kind=rtc seq=0", b"DATA kind=rtc seq=1"),
            (b"data=QxAAAA==", b"data=XXXXXXXX"),
            (b"PASS error=ESP_OK", b"FAIL error=ESP_FAIL"),
        ]:
            with self.subTest(before=before):
                self.assertTrue(before in reply, repr(before))
                self.rejected(reply.replace(before, after, 1))
        self.rejected(sample(clock=63)[0])
        self.rejected(b"x" * 4100 + b"\n")
        self.rejected(b"PCBACKUP FAIL error=ESP_ERR_INVALID_STATE\n")

    def test_partial_read_and_silence_timeout(self):
        for wire in (b"", sample()[0][:3000]):
            with self.subTest(n=len(wire)):
                ticks = iter(range(50000))
                with patch.object(chroma.time, "monotonic", side_effect=lambda: next(ticks) * 0.1):
                    self.rejected(wire)

    def test_existing_folder_refused_before_opening(self):
        self.output.mkdir()
        original = self.output / "keep.sav"
        original.write_bytes(b"keep")
        with patch.object(chroma, "_open_port") as opening:
            with self.assertRaises(FileExistsError):
                chroma.backup("COM7", self.output)
            opening.assert_not_called()
        self.assertEqual(original.read_bytes(), b"keep")

    def test_partial_local_write_rolls_back(self):
        with patch.object(chroma.os, "fsync", side_effect=[None, OSError("disk full")]):
            with self.assertRaises(OSError):
                self.receive(sample()[0])
        self.assertFalse(self.output.exists())

    def test_wrong_port_rejected_before_serial_open(self):
        serial = Mock()
        fake = SimpleNamespace(device="COM7", vid=0x33aa, pid=0x0120)
        modules = {"serial": serial, "serial.tools": Mock(),
                   "serial.tools.list_ports": SimpleNamespace(comports=lambda: [fake])}
        with patch.dict("sys.modules", modules):
            with self.assertRaises(chroma.BackupError):
                chroma.backup("COM7", self.output)
        serial.Serial.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_confirmed_port_configured_before_open(self):
        serial = Mock()
        link = serial.Serial.return_value
        fake = SimpleNamespace(device="COM7", vid=0x374e, pid=0x0101)
        modules = {"serial": serial, "serial.tools": Mock(),
                   "serial.tools.list_ports": SimpleNamespace(comports=lambda: [fake])}

        def check_open():
            self.assertFalse(link.rts)
            self.assertFalse(link.dtr)
            self.assertEqual(link.port, "COM7")

        link.open.side_effect = check_open
        with patch.dict("sys.modules", modules):
            self.assertIs(chroma._open_port("com7"), link)
        serial.Serial.assert_called_once_with(port=None, baudrate=2_000_000,
                                              timeout=0.25, write_timeout=2)
        link.open.assert_called_once_with()

    def test_incomplete_usb_command_never_retries(self):
        for counts in ([1], [2, 10]):
            with self.subTest(counts=counts):
                with patch.object(Wire, "write", side_effect=counts) as sender:
                    self.rejected(b"")
                self.assertEqual(sender.call_count, len(counts))


if __name__ == "__main__":
    unittest.main()
