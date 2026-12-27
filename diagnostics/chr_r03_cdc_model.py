#!/usr/bin/env python3
"""Offline model of pinned FPGA CDC control lines and strict trace policy.

No device imports, capture adapters, serial access, USB calls, or executable
USB request generator. Test inputs are synthetic normalized event records.
"""
from dataclasses import dataclass
import hashlib
import struct
import unittest

FPGA_COMMIT = "a01aa375147943cbcd4a41f41585220d55e0c28a"
CTRL_IF = 2
DATA_IN = 0x83
NOTIFY_IN = 0x84
MAX_EVENTS = 20000
MAX_TOTAL = 1 << 20


class TraceFault(ValueError):
    pass


@dataclass(frozen=True)
class Signals:
    """Internal EN/IO0 requests from source; not physical pin timing."""
    en_request: bool
    io0_request: bool


def model_signals(dtr: bool, rts: bool, usb_locked: bool = True):
    """top.v 692–704. At lock loss only the internal requests are modelled."""
    if any(type(v) is not bool for v in (dtr, rts, usb_locked)):
        raise TraceFault("invalid control-line type")
    return Signals(not rts, not (dtr or rts)) if usb_locked else Signals(True, True)


@dataclass(frozen=True)
class Setup:
    request_type: int
    request: int
    value: int
    index: int
    length: int


def decode_setup(raw):
    if type(raw) is not bytes or len(raw) != 8:
        raise TraceFault("malformed control setup packet")
    return Setup(*struct.unpack("<BBHHH", raw))


def policy_setup(raw):
    """Exact post-enumeration allowlist; no SET requests, even zero values."""
    packet = decode_setup(raw)
    if packet != Setup(0xa1, 0x21, 0, CTRL_IF, 7):
        raise TraceFault("control request outside read-only allowlist")
    return packet


@dataclass(frozen=True)
class Event:
    kind: str
    endpoint: int
    data: bytes = b""


@dataclass(frozen=True)
class Verdict:
    events: int
    data_bytes: int
    data_sha256: str


def audit(events, *, complete):
    """Validate synthetic, fully normalized *post-enumeration* traces.

    Complete means an independently qualified recorder covered the session from
    before open to after close, including control transfers and bus events.
    The boolean is a fixture assertion, not a proof of real capture completeness.
    Each setup event is the request; a ctrl-in event is its exact data reply.
    Bulk and interrupt events are completed transactions with direction encoded.
    A trace with zero data bytes is not proof of communication.
    """
    if complete is not True or type(events) not in (list, tuple):
        raise TraceFault("capture completeness not established")
    if not 1 <= len(events) <= MAX_EVENTS:
        raise TraceFault("empty or oversized trace")
    pending = False
    total = 0
    payload_count = 0
    digest = hashlib.sha256()
    for event in events:
        if (type(event) is not Event or type(event.kind) is not str
                or type(event.endpoint) is not int or type(event.data) is not bytes):
            raise TraceFault("invalid event")
        total += len(event.data)
        if total > MAX_TOTAL:
            raise TraceFault("capture size exceeds bound")
        if event.kind == "setup":
            if event.endpoint != 0 or pending:
                raise TraceFault("wrong setup endpoint or incomplete previous request")
            policy_setup(event.data)
            pending = True
        elif event.kind == "ctrl-in":
            if event.endpoint != 0x80 or not pending or len(event.data) != 7:
                raise TraceFault("unexpected or truncated control reply")
            pending = False
        elif event.kind == "bulk-in" and event.endpoint == DATA_IN:
            # Completed byte stream fragments: total bounded, no device send.
            digest.update(event.data)
            payload_count += len(event.data)
        elif event.kind == "interrupt-in" and event.endpoint == NOTIFY_IN:
            # Not parsed or counted as UART data.
            if len(event.data) > 8:
                raise TraceFault("notification exceeds endpoint packet size")
        else:
            # Bulk OUT including empty packet, bus resets, gaps, other
            # endpoints and vendor/unknown events are all disqualifying.
            raise TraceFault("event outside receive-only allowlist")
    if pending:
        raise TraceFault("incomplete control request")
    if not payload_count:
        raise TraceFault("no received UART payload")
    return Verdict(len(events), payload_count, digest.hexdigest())


# Offline fixture only. These are byte sequences already captured or constructed
# for testing. The module has no device-facing operation.
GET = bytes.fromhex("a121000002000700")
GOOD_REPLY = bytes.fromhex("00c20100000008")
PAYLOAD = b"synthetic serial log"


class Tests(unittest.TestCase):
    def assert_reject(self, events, complete=True):
        with self.assertRaises(TraceFault):
            audit(events, complete=complete)

    def test_truth_table(self):
        expected = {(False, False): (True, True), (True, False): (True, False),
                    (False, True): (False, False), (True, True): (False, False)}
        for (dtr, rts), (en, io0) in expected.items():
            with self.subTest(dtr=dtr, rts=rts):
                self.assertEqual(model_signals(dtr, rts), Signals(en, io0))
                self.assertEqual(model_signals(dtr, rts, False), Signals(True, True))

    def test_signal_type(self):
        with self.assertRaises(TraceFault):
            model_signals(1, False)

    def test_read_only_payload(self):
        v = audit([Event("bulk-in", DATA_IN, PAYLOAD)], complete=True)
        self.assertEqual(v.data_bytes, len(PAYLOAD))
        self.assertEqual(v.data_sha256, hashlib.sha256(PAYLOAD).hexdigest())

    def test_get_line_coding(self):
        v = audit([Event("setup", 0, GET), Event("ctrl-in", 0x80, GOOD_REPLY),
                   Event("interrupt-in", NOTIFY_IN, b"12345678"),
                   Event("bulk-in", DATA_IN, PAYLOAD)], complete=True)
        self.assertEqual((v.events, v.data_bytes), (4, len(PAYLOAD)))

    def test_setup_decode(self):
        self.assertEqual(decode_setup(GET), Setup(0xa1, 0x21, 0, 2, 7))

    def test_dtr_rts_all_values_rejected(self):
        for bits in range(4):
            with self.subTest(bits=bits):
                raw = bytes([0x21, 0x22, bits, 0, 2, 0, 0, 0])
                self.assert_reject([Event("setup", 0, raw), Event("bulk-in", DATA_IN, PAYLOAD)])

    def test_set_line_coding_rejected(self):
        self.assert_reject([Event("setup", 0, bytes.fromhex("2120000002000700"))])

    def test_other_control_rejected(self):
        for raw in ("4001000000000000", "a121000003000700", "a121000002000600",
                    "a121010002000700", "8006000100001200"):
            self.assert_reject([Event("setup", 0, bytes.fromhex(raw))])

    def test_malformed_setup(self):
        for raw in (GET[:-1], GET + b"\0", bytearray(GET)):
            self.assert_reject([Event("setup", 0, raw)])

    def test_bulk_out_even_empty_rejected(self):
        for payload in (b"", b"payload"):
            self.assert_reject([Event("bulk-in", DATA_IN, PAYLOAD), Event("bulk-out", 3, payload)])

    def test_no_video_mixing(self):
        self.assert_reject([Event("bulk-in", 0x81, PAYLOAD)])

    def test_bus_state_and_unknown_rejected(self):
        for name in ("bus-reset", "gap", "disconnect", "unknown"):
            self.assert_reject([Event("bulk-in", DATA_IN, PAYLOAD), Event(name, 0)])

    def test_invalid_reply(self):
        for response in (b"", b"123456", b"12345678"):
            self.assert_reject([Event("setup", 0, GET), Event("ctrl-in", 0x80, response)])
        self.assert_reject([Event("ctrl-in", 0x80, GOOD_REPLY)])

    def test_incomplete_control(self):
        self.assert_reject([Event("setup", 0, GET), Event("bulk-in", DATA_IN, PAYLOAD)])
        self.assert_reject([Event("setup", 0, GET), Event("setup", 0, GET)])

    def test_wrong_endpoint(self):
        self.assert_reject([Event("setup", 1, GET)])
        self.assert_reject([Event("bulk-in", 3, PAYLOAD)])
        self.assert_reject([Event("interrupt-in", NOTIFY_IN, b"123456789")])

    def test_no_payload(self):
        self.assert_reject([])
        self.assert_reject([Event("bulk-in", DATA_IN)])
        self.assert_reject([Event("setup", 0, GET), Event("ctrl-in", 0x80, GOOD_REPLY)])

    def test_incomplete_capture(self):
        self.assert_reject([Event("bulk-in", DATA_IN, PAYLOAD)], complete=False)

    def test_capture_limits(self):
        self.assert_reject([Event("bulk-in", DATA_IN, b"x" * (MAX_TOTAL + 1))])
        self.assert_reject([Event("bulk-in", DATA_IN, b"x")] * (MAX_EVENTS + 1))

    def test_split_hash(self):
        v = audit([Event("bulk-in", DATA_IN, PAYLOAD[:8]),
                   Event("bulk-in", DATA_IN, PAYLOAD[8:])], complete=True)
        self.assertEqual(v.data_sha256, hashlib.sha256(PAYLOAD).hexdigest())


if __name__ == "__main__":
    unittest.main(verbosity=2)
