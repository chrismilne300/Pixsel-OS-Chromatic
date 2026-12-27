#!/usr/bin/env python3
"""Offline read-only sector verification model. No USB, device, file or radio IO."""
from dataclasses import dataclass
from hashlib import sha256
from binascii import crc_hqx
import unittest

BLOCK_BYTES = 512
MAX_R1_POLLS = 10
MAX_TOKEN_POLLS = 40000
MAX_BUSY_POLLS = 64  # fixture policy, NOT calibrated physical timing


class ReadFault(ValueError):
    pass


def cmd17(lba, block_addressed):
    """Encode the only permitted model command. No generic command path."""
    if type(block_addressed) is not bool or type(lba) is not int or not 0 <= lba <= 0xffffffff:
        raise ReadFault("invalid addressing")
    arg = lba if block_addressed else lba * BLOCK_BYTES
    if arg > 0xffffffff:
        raise ReadFault("byte address overflow")
    packet = bytes([0x51]) + arg.to_bytes(4, "big")
    crc = 0
    for byte in packet:
        for bit in range(7, -1, -1):
            v = ((byte >> bit) & 1) ^ ((crc >> 6) & 1)
            crc = (crc << 1) & 0x7f
            if v:
                crc ^= 9
    return packet + bytes([(crc << 1) | 1])


def bounded_poll(values, limit, pending, label):
    for i, value in enumerate(values[:limit]):
        if not pending(value):
            return i, value
    raise ReadFault(label + " timeout")


@dataclass(frozen=True)
class Fixture:
    requested_frame: bytes
    busy: bytes
    r1: bytes
    data: bytes  # token polling bytes, payload and CRC16


def verified_sector(lba, block_addressed, fixture):
    if type(fixture) is not Fixture or any(type(v) is not bytes for v in
            (fixture.requested_frame, fixture.busy, fixture.r1, fixture.data)):
        raise ReadFault("invalid fixture")
    if fixture.requested_frame != cmd17(lba, block_addressed):
        raise ReadFault("unexpected command or address")
    # model single register BUSY poll, not a byte-by-byte physical transport
    bounded_poll(fixture.busy, MAX_BUSY_POLLS, lambda v: v & 0x80, "busy")
    i, r1 = bounded_poll(fixture.r1, MAX_R1_POLLS, lambda v: v & 0x80, "R1")
    if r1 != 0 or i + 1 != len(fixture.r1):
        raise ReadFault("rejected or malformed R1")
    i, token = bounded_poll(fixture.data, MAX_TOKEN_POLLS, lambda v: v == 0xff, "data")
    if token != 0xfe:
        raise ReadFault("invalid data token")
    # No slicing unbounded trailing bytes.
    if len(fixture.data) != i + 1 + BLOCK_BYTES + 2:
        raise ReadFault("wrong payload length")
    block = fixture.data[i + 1:i + 1 + BLOCK_BYTES]
    crc = int.from_bytes(fixture.data[-2:], "big")
    if crc_hqx(block, 0) != crc:
        raise ReadFault("data CRC mismatch")
    return block


class ReadModel:
    """Single-sector cache; validity is committed only after complete validation."""
    def __init__(self, block_addressed):
        if type(block_addressed) is not bool:
            raise ReadFault("unknown card addressing")
        self._mode = block_addressed
        self._cache = None

    @property
    def cache(self):
        return self._cache

    def read(self, lba, offset, count, fixture=None, *, fresh=False):
        try:
            cmd17(lba, self._mode)
            if (type(offset) is not int or type(count) is not int
                    or not 0 <= offset <= BLOCK_BYTES or not 0 <= count <= BLOCK_BYTES - offset):
                raise ReadFault("invalid slice")
            if fixture is None and not fresh and self._cache is not None and self._cache[0] == lba:
                return self._cache[1][offset:offset + count]
            # Passing a fixture always verifies a fresh response.
            self._cache = None
            block = verified_sector(lba, self._mode, fixture)
            self._cache = (lba, block)
            return block[offset:offset + count]
        except ReadFault:
            self._cache = None
            raise


def verify_pair(lba, mode, first, second):
    """Two independent scripted responses; never satisfy second from cache."""
    if first is second:
        raise ReadFault("two separate fixtures required")
    reader = ReadModel(mode)
    a = reader.read(lba, 0, BLOCK_BYTES, first, fresh=True)
    b = reader.read(lba, 0, BLOCK_BYTES, second, fresh=True)
    if a != b:
        raise ReadFault("independent sector reads disagree")
    return sha256(a).hexdigest()


def fixture(lba=7, mode=True, block=None, **changes):
    if block is None:
        block = bytes((i + lba) & 255 for i in range(BLOCK_BYTES))
    args = dict(requested_frame=cmd17(lba, mode), busy=b"\x80\x00", r1=b"\xff\x00",
                data=b"\xff\xfe" + block + crc_hqx(block, 0).to_bytes(2, "big"))
    args.update(changes)
    return Fixture(**args)


class Tests(unittest.TestCase):
    def assert_rejected(self, changed):
        with self.assertRaises(ReadFault):
            verified_sector(7, True, changed)

    def test_crc_reference(self):
        self.assertEqual(crc_hqx(b"123456789", 0), 0x31c3)
        self.assertEqual(cmd17(0, True).hex(), "510000000055")

    def test_verified_pair(self):
        expected = sha256(bytes((i + 7) & 255 for i in range(512))).hexdigest()
        self.assertEqual(verify_pair(7, True, fixture(), fixture()), expected)

    def test_pair_disagreement(self):
        with self.assertRaises(ReadFault):
            verify_pair(7, True, fixture(), fixture(block=bytes(512)))

    def test_same_fixture_rejected(self):
        f = fixture()
        with self.assertRaises(ReadFault):
            verify_pair(7, True, f, f)

    def test_reject_write_command(self):
        for opcode in (0x58, 0x59, 0x60, 0x61, 0x66):
            with self.subTest(opcode=opcode):
                self.assert_rejected(fixture(requested_frame=bytes([opcode]) + cmd17(7, True)[1:]))

    def test_wrong_lba(self):
        self.assert_rejected(fixture(8))

    def test_busy_timeout(self):
        self.assert_rejected(fixture(busy=b"\x80" * MAX_BUSY_POLLS + b"\x00"))

    def test_r1_timeout(self):
        self.assert_rejected(fixture(r1=b"\xff" * MAX_R1_POLLS + b"\x00"))

    def test_r1_error(self):
        self.assert_rejected(fixture(r1=b"\x04"))

    def test_bad_token(self):
        self.assert_rejected(fixture(data=b"\x0b"))

    def test_token_timeout(self):
        self.assert_rejected(fixture(data=b"\xff" * MAX_TOKEN_POLLS + fixture().data))

    def test_truncated(self):
        for n in (0, 1, 2, 511, 515):
            with self.subTest(n=n):
                self.assert_rejected(fixture(data=fixture().data[:n]))

    def test_extra_data(self):
        self.assert_rejected(fixture(data=fixture().data + b"\x00"))

    def test_corrupt_crc(self):
        data = fixture().data
        self.assert_rejected(fixture(data=data[:-1] + bytes([data[-1] ^ 1])))

    def test_corrupt_payload(self):
        data = bytearray(fixture().data)
        data[5] ^= 1
        self.assert_rejected(fixture(data=bytes(data)))

    def test_cache_not_poisoned(self):
        r = ReadModel(True)
        self.assertEqual(r.read(7, 0, 1, fixture()), b"\x07")
        with self.assertRaises(ReadFault):
            r.read(8, 0, 1, fixture(8, data=b"\xff"))
        self.assertIsNone(r.cache)
        with self.assertRaises(ReadFault):
            r.read(8, 0, 1)
        self.assertEqual(r.read(8, 0, 1, fixture(8)), b"\x08")

    def test_sdsc_collision_prevented(self):
        r = ReadModel(False)
        self.assertEqual(cmd17(2, False)[1:5], b"\x00\x00\x04\x00")
        self.assertEqual(r.read(2, 0, 1, fixture(2, False)), b"\x02")
        self.assertEqual(r.read(2, 1, 1), b"\x03")
        with self.assertRaises(ReadFault):
            r.read(1024, 0, 1)
        self.assertEqual(r.read(1024, 0, 1, fixture(1024, False, bytes([99])*512)), b"c")

    def test_slice_bounds(self):
        for offset, count in [(-1, 1), (0, -1), (512, 1), (511, 2), (0, 513), (True, 1)]:
            with self.subTest(offset=offset, count=count), self.assertRaises(ReadFault):
                ReadModel(True).read(7, offset, count, fixture())
        self.assertEqual(ReadModel(True).read(7, 511, 1, fixture()), b"\x06")

    def test_read_fresh_cannot_use_cache(self):
        r = ReadModel(True)
        r.read(7, 0, 512, fixture())
        with self.assertRaises(ReadFault):
            r.read(7, 0, 512, fresh=True)
        self.assertIsNone(r.cache)

    def test_lba_bounds(self):
        for lba, mode in [(-1, True), (2**32, True), (2**23, False), (True, True), (0, None)]:
            with self.subTest(lba=lba, mode=mode), self.assertRaises(ReadFault):
                cmd17(lba, mode)
        self.assertEqual(cmd17(2**23-1, False)[1:5], b"\xff\xff\xfe\x00")


if __name__ == "__main__":
    unittest.main(verbosity=2)
