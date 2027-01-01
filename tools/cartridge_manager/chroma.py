"""Pixsel's receive-only cartridge backup adapter for ChroMagician protocol 2.

Python 3.10+. The live path needs pyserial 3.5 and a compatible firmware in
USB transfer mode (Player 1). No installer, restore, SD or programming API.
Use a known original GB/GBC cartridge. A USB ID or header cannot authenticate
a physical cartridge or distinguish a flashcart emulating that header.
The firmware selects banks, enables RAM reads and may latch clock registers.
Opening a serial port can reset a device on some drivers. Finish saving first.

Independent implementation from interoperability observations in these GPLv3
projects. No external source or cartridge data is bundled here.
https://github.com/cursedtoast2/ChroMagician/tree/7e3dbe92aacd030a811f2343c350ef73949ded7d
  v1.0.3 crates/chromatic-backup-core/src/ lib.rs, protocol.rs and rom.rs
https://github.com/agentichunter-blip/magic-trick/tree/bbab276c8df6b7d6fb0e0475df7c9a875bffd595
  beta.47 mcu/main/ pc_backup.c, cart_backup.c and cart_mapper.c
Internal reference 17a1308f4957aeaf152dd62e0dbfc3486948d490 in
chrismilne300/Pixsel-OS-Chromatic. R04 models the Win32 serial backend,
R20 models sector traffic. Neither implements this USB backup protocol.
Qualification is limited to synthetic protocol tests. No live-device claim.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import os
from pathlib import Path
import re
import time
import zlib


class BackupError(RuntimeError):
    """The transfer, firmware response or cartridge data could not be verified."""


_HEADER_MARK_SHA256 = "daf4cabdc852baa0291849203f0b41fd0b4ecd58e0d7aff4a509f5de4d7f9a2e"
_SIZES = {n: 32768 << n for n in range(9)}
_SIZES.update({0x52: 72 * 16384, 0x53: 80 * 16384, 0x54: 96 * 16384})
_RAM = (0, 2048, 8192, 32768, 131072, 65536)
_MBC2 = {0x05, 0x06}
_CLOCK = {0x0F, 0x10}
_NO_RAM = {0x00, 0x01, 0x0F, 0x11, 0x19, 0x1C}
_WITH_RAM = {0x02, 0x03, 0x08, 0x09, 0x10, 0x12, 0x13, 0x1A, 0x1B, 0x1D, 0x1E, 0xFF}
_REQUEST = b"pcbackup --rom --sav\r\n"


def _check(ok, message):
    if not ok:
        raise BackupError(message)


def _number(fields, key, *, hex_value=False):
    value = fields.get(key, "")
    fmt = r"(?:0[xX])?[0-9a-fA-F]{1,8}" if hex_value else r"[0-9]{1,9}"
    _check(re.fullmatch(fmt, value), f"Invalid or absent {key} in cartridge response")
    return int(value, 16 if hex_value else 10)


def _open_port(port):
    try:
        import serial
        from serial.tools.list_ports import comports
    except ImportError as exc:
        raise BackupError("Chromatic USB backup requires pyserial 3.5.") from exc
    _check(isinstance(port, str) and port.strip(), "Select a Chromatic serial port.")
    matches = [p for p in comports() if p.device.casefold() == port.casefold()]
    _check(len(matches) == 1 and (matches[0].vid, matches[0].pid) == (0x374E, 0x0101),
           "Select the Chromatic Player 1 serial port (USB 374E:0101).")
    link = serial.Serial(port=None, baudrate=2_000_000, timeout=0.25, write_timeout=2)
    link.dtr = link.rts = False
    link.port = matches[0].device
    link.open()
    return link


class _Reader:
    """Bound both total run time and silence, including partial serial reads."""

    def __init__(self, link):
        self.link = link
        self.stop = time.monotonic() + 600
        self.idle = time.monotonic() + 20

    def take(self, count):
        buf = bytearray()
        while len(buf) < count:
            _check(time.monotonic() < min(self.idle, self.stop),
                   "Timed out waiting for the cartridge. Check USB TRANSFERS and the cable.")
            block = self.link.read(count - len(buf))
            if block:
                _check(len(block) <= count - len(buf), "Unexpected USB framing")
                buf.extend(block)
                self.idle = time.monotonic() + 20
        return buf

    def record(self, expected):
        # Never apply line parsing to ROM/RAM payloads. Boot logs and the
        # command echo can precede the first protocol record.
        for _ in range(128):
            line = bytearray()
            while not line.endswith(b"\n"):
                _check(len(line) < 4096, "Overlong USB status line")
                line.extend(self.take(1))
            _, marker, tail = line.partition(b"PCBACKUP ")
            if not marker:
                continue
            try:
                words = tail.decode("ascii").split()
            except UnicodeDecodeError as exc:
                raise BackupError("Invalid USB status encoding") from exc
            _check(words, "Missing USB status")
            fields = {}
            for token in words[1:]:
                key, sep, value = token.partition("=")
                _check(sep and key and key not in fields, "Malformed USB status fields")
                fields[key] = value
            if words[0] == "FAIL":
                raise BackupError("Chromatic backup failed: " + fields.get("error", "unknown error"))
            _check(words[0] == expected, f"Expected {expected}, received {words[0]}")
            return fields
        raise BackupError("No cartridge protocol response")


def _check_rom(data, mapper, colour, save_size):
    _check(hashlib.sha256(data[0x104:0x134]).hexdigest() == _HEADER_MARK_SHA256,
           "Cartridge header signature mismatch")
    _check((-sum(data[0x134:0x14D]) - 25) % 256 == data[0x14D],
           "Cartridge header checksum mismatch")
    checksum = (sum(data) - data[0x14E] - data[0x14F]) % 65536
    _check(checksum == int.from_bytes(data[0x14E:0x150], "big"),
           "ROM global checksum mismatch. The backup was not published.")
    _check(data[0x147] == mapper and data[0x143] >> 7 == colour
           and _SIZES.get(data[0x148]) == len(data), "ROM differs from cartridge metadata")
    code = data[0x149]
    _check(code < len(_RAM), "Unknown cartridge RAM size")
    expected = 512 if mapper in _MBC2 else _RAM[code]
    _check(expected == save_size, "ROM and cartridge disagree on save size")


def _clock(reader):
    fields = reader.record("DATA")
    _check(fields.get("kind") == "rtc" and _number(fields, "seq") == 0
           and _number(fields, "size") == 4, "Invalid RTC framing")
    try:
        data = base64.b64decode(fields.get("data", ""), validate=True)
    except binascii.Error as exc:
        raise BackupError("Invalid RTC encoding") from exc
    _check(len(data) == 4 and zlib.crc32(data) == _number(fields, "crc", hex_value=True),
           "RTC block checksum mismatch")
    state = int.from_bytes(data, "little")
    _check(state >> 29 == 0 and (state & 63) < 60 and ((state >> 6) & 63) < 60
           and ((state >> 12) & 31) < 24 and ((state >> 17) & 1023) < 512,
           "Invalid cartridge clock state")
    return data


def _receive(link, progress):
    reader = _Reader(link)
    info = reader.record("INFO")
    _check(info.get("protocol") == "2" and info.get("transport") == "usb-bulk",
           "ChroMagician USB bulk protocol 2 is required.")
    mapper = _number(info, "type", hex_value=True)
    colour, rtc = _number(info, "color"), _number(info, "rtc")
    size, ram = _number(info, "rom"), _number(info, "sav")
    title = info.get("title")
    _check(title is not None and re.fullmatch(r"(?:[0-9A-Fa-f]{2}){0,16}", title),
           "Invalid game title")
    _check(colour in (0, 1) and rtc in (0, 1) and (not rtc or mapper in _CLOCK),
           "Invalid cartridge flags")
    _check(size in _SIZES.values() and (
        (mapper in _NO_RAM and ram == 0) or (mapper in _MBC2 and ram == 512)
        or (mapper in _WITH_RAM and ram in _RAM[1:])), "Unsupported mapper or cartridge size")
    name = bytes.fromhex(title).decode("ascii", "replace").split("\0", 1)[0]
    stem = "Cart-" + (re.sub("[^A-Za-z0-9_-]+", "_", name).strip("_") or "Untitled")
    files = {}
    for kind, length in (("rom", size), ("sav", ram), ("rtc", 4 * rtc)):
        if length == 0:
            continue
        begin = reader.record("BEGIN")
        _check(begin.get("kind") == kind and _number(begin, "size") == length,
               f"Incorrect {kind} transfer header")
        if kind == "rtc":
            data = _clock(reader)
        else:
            data = bytearray()
            wire = (length + 1023) // 1024 * 1024
            last = -1
            while len(data) < wire:
                data.extend(reader.take(min(wire - len(data), 16384)))
                pct = 100 * len(data) // wire
                if pct // 5 > last:
                    progress(f"Receiving {kind.upper()} {pct}%")
                    last = pct // 5
            del data[length:]
            if kind == "sav" and mapper in _MBC2:
                data = bytearray(x & 15 for x in data)
        end = reader.record("END")
        _check(end.get("kind") == kind and _number(end, "size") == len(data)
               and _number(end, "crc", hex_value=True) == zlib.crc32(data),
               f"Invalid {kind} length or checksum")
        if kind == "rom":
            _check_rom(data, mapper, colour, ram)
        files[kind] = data
    _check(reader.record("PASS").get("error", "ESP_OK") == "ESP_OK", "Unsuccessful transfer")
    if mapper in _CLOCK and not rtc:
        progress("The cartridge clock could not be confirmed. No RTC file was received.")
    return stem, ".gbc" if colour else ".gb", files


def backup(port: str, output_dir: Path, progress=print) -> tuple[Path, Path | None]:
    """Create a NEW folder and return the verified ROM and optional save paths.

    An RTC snapshot, when provided, is a separate four-byte .rtc file with
    the same stem. No padding is added to saves. No cartridge state is
    imported. A host request is sent over USB only to the selected port.
    """
    folder = Path(output_dir)
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    created = []
    try:
        with _open_port(port) as link:
            time.sleep(3)
            link.reset_input_buffer()
            _check(link.write(b"\r\n") == 2, "Incomplete USB synchronisation")
            time.sleep(0.2)
            link.reset_input_buffer()
            _check(link.write(_REQUEST) == len(_REQUEST), "Incomplete backup request")
            stem, ext, files = _receive(link, progress)
        # Hold bounded, verified data in memory until the entire transfer passes.
        for kind, data in files.items():
            path = folder / (stem + (ext if kind == "rom" else "." + kind))
            with path.open("xb") as output:
                created.append(path)
                _check(output.write(data) == len(data), "Short backup file write")
                output.flush()
                os.fsync(output.fileno())
            _check(path.read_bytes() == data, "Saved file did not verify")
        return folder / (stem + ext), folder / (stem + ".sav") if "sav" in files else None
    except BaseException:
        for path in created:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
        try:
            folder.rmdir()
        except OSError:
            pass
        raise
