"""CHR-R20 offline-only frame bridge. No USB, SPI, storage or register interface.

Reuses the pinned R02 sector verifier without changing its framing or CRC rules.
The channel is a scripted in-memory fault fixture, *not* a Kaico controller API.
Its open/close lifecycle models a software requirement, not a recovered ABI.
"""
from dataclasses import replace
from collections import Counter
from chr_r02_sector_model import (
    Fixture, ReadFault, MAX_TOKEN_POLLS, MAX_BUSY_POLLS, MAX_R1_POLLS,
    fixture, verified_sector,
)


class FixtureChannel:
    """Metadata-only synthetic source. Each open creates an independent frame."""
    def __init__(self, capacity, sectors, fault_lba, *, block_addressed=True):
        self.capacity = capacity
        self.sectors = dict(sectors)
        self.fault_lba = fault_lba
        self.block_addressed = block_addressed
        self.fault = ""
        self.generation = 1
        self.connected = True
        self.active = False
        self.opened = self.closed = 0
        self.rejected = 0
        self.counts = Counter()

    def session(self):
        return (self.capacity, self.generation) if self.connected else None

    def allowed(self, lba):
        return type(lba) is int and 0 <= lba < self.capacity and lba in self.sectors

    def open_frame(self, lba):
        if self.active or not self.connected or not self.allowed(lba):
            self.rejected += 1
            return None
        if lba == self.fault_lba and self.fault == "open":
            self.rejected += 1
            return None
        data = self.sectors[lba]
        f = fixture(lba, self.block_addressed, data)
        self.active = True
        self.opened += 1
        self.counts[lba] += 1
        if lba != self.fault_lba:
            return f
        if self.fault == "busy":
            return replace(f, busy=b"\x80" * MAX_BUSY_POLLS + b"\x00")
        if self.fault == "r1_timeout":
            return replace(f, r1=b"\xff" * MAX_R1_POLLS + b"\x00")
        if self.fault == "r1_error":
            return replace(f, r1=b"\x04")
        if self.fault == "wrong_lba":
            return fixture(lba+1, self.block_addressed, data)
        if self.fault == "token":
            return replace(f, data=b"\xff\x0b" + f.data[2:])
        if self.fault == "token_timeout":
            return replace(f, data=b"\xff"*MAX_TOKEN_POLLS + f.data)
        if self.fault == "truncated":
            return replace(f, data=f.data[:-1])
        if self.fault == "extra":
            return replace(f, data=f.data + b"\x00")
        if self.fault == "crc":
            return replace(f, data=f.data[:-1]+bytes([f.data[-1]^1]))
        if self.fault == "corruption":
            d=bytearray(f.data); d[30]^=1
            return replace(f,data=bytes(d))
        if self.fault == "drift" and not self.counts[lba] & 1:
            # Valid new frame and CRC but altered payload: R19 must reject pair.
            d=bytearray(data);d[250]^=1
            return fixture(lba,self.block_addressed,bytes(d))
        return f

    def close_frame(self, lba):
        if not self.active:
            raise AssertionError("closing an inactive frame")
        self.closed += 1
        self.active = False
        if lba == self.fault_lba:
            if self.fault == "disconnect":
                self.connected = False
            if self.fault == "identity":
                self.generation += 1
            if self.fault == "close":
                return False
        return True


class FrameReader:
    def __init__(self, channel):
        self.channel = channel
        self.faults = Counter()

    def read_sector(self, lba):
        """Return bytes only if exact R02 validation AND cleanup succeeded."""
        try:
            frame = self.channel.open_frame(lba)
        except Exception:
            # open is contractually atomic; a backend failing mid-open would not
            # meet this fixture contract and requires future independent testing.
            self.faults["open exception"] += 1
            return None
        if frame is None:
            self.faults["open refused"] += 1
            return None
        block = None
        try:
            if type(frame) is not Fixture:
                raise ReadFault("invalid frame")
            block = verified_sector(lba, self.channel.block_addressed, frame)
        except (ReadFault, ValueError) as fault:
            self.faults[str(fault)] += 1
        finally:
            try:
                clean = self.channel.close_frame(lba)
            except Exception:
                clean = False
            if not clean:
                self.faults["cleanup failure"] += 1
                block = None
        return block
