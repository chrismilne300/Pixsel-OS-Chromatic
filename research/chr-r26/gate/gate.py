"""R26 synthetic-only sector gate, reproducing R19 pairing and R21 known-reference checks.

The upstream callable supplies *one* full 512-byte CPU copy per invocation.
There is no physical device discovery, storage API, or electrical CRC here.
"""
from hashlib import sha256
from struct import pack
from types import MappingProxyType
from zlib import crc32

SIZE = 512
DOMAIN = b"R26 synthetic metadata sector map v1\0"

def reference_digest(sectors, capacity):
    h = sha256(DOMAIN + pack("<II", capacity, len(sectors)))
    for lba, sector in sorted(sectors.items()):
        h.update(pack("<I", lba) + sector)
    return h.hexdigest()

class VerifiedProvider:
    def __init__(self, transport, reference_sectors, capacity, *, max_reads=1024,
                 expected_reference_sha256=None):
        if type(capacity) is not int or not 1 <= capacity <= 0xffffffff:
            raise ValueError("invalid capacity")
        if type(max_reads) is not int or not 0 < max_reads <= 1024:
            raise ValueError("invalid raw-call budget")
        if not callable(transport):
            raise ValueError("transport not callable")
        sectors = dict(reference_sectors)
        if not sectors or any(type(lba) is not int or not 0 <= lba < capacity
                              or type(s) is not bytes or len(s) != SIZE
                              for lba, s in sectors.items()):
            raise ValueError("invalid synthetic reference")
        self._refs = MappingProxyType(sectors)
        self._capacity = capacity
        self._transport = transport
        self._max_reads = max_reads
        self.reference_sha256 = reference_digest(sectors, capacity)
        if expected_reference_sha256 is not None and (
                expected_reference_sha256 != self.reference_sha256):
            raise ValueError("reference digest mismatch")
        self.allowed = frozenset(sectors)
        self.attempts = self.requests = self.accepted = 0
        self.fault = None
        self.records = []
        self._inflight = False

    @property
    def clean(self):
        return self.fault is None

    def invalidate(self, reason="closed"):
        if self.fault is None:
            self.fault = reason or "closed"

    def __call__(self, lba):
        self.requests += 1
        record = {"request": self.requests,
                  "lba": lba if type(lba) is int else None,
                  "raw_attempts": 0, "returned_bytes": 0}
        self.records.append(record)
        def fail(reason):
            self.invalidate(reason)
            record["result"] = self.fault
            return None
        if not self.clean:
            return fail("closed")
        if self._inflight:
            return fail("reentrant")
        if type(lba) is not int or not 0 <= lba < self._capacity:
            return fail("invalid-lba")
        if lba not in self._refs:
            return fail("outside-reference-allowlist")
        # Reserve a whole pair, never issue one unpairable raw read.
        if self.attempts + 2 > self._max_reads:
            return fail("raw-read-budget")
        reference = self._refs[lba]
        record["reference_crc32"] = f"{crc32(reference):08x}"
        record["reference_sha256"] = sha256(reference).hexdigest()
        copies = []
        self._inflight = True
        try:
            for _ in range(2):
                self.attempts += 1
                record["raw_attempts"] += 1
                try:
                    s = self._transport(lba)
                except Exception:
                    return fail("transport-exception")
                if not self.clean:
                    return fail("closed")
                if s is None:
                    return fail("transport-failed")
                if type(s) is not bytes or len(s) != SIZE:
                    return fail("invalid-transport-sector")
                copies.append(s)
            record["copy_crc32"] = [f"{crc32(s):08x}" for s in copies]
            record["copy_sha256"] = [sha256(s).hexdigest() for s in copies]
            if copies[0] != copies[1]:
                return fail("paired-byte-mismatch")
            if crc32(copies[0]) != crc32(reference):
                return fail("reference-crc32-mismatch")
            if copies[0] != reference:
                return fail("full-byte-mismatch")
            self.accepted += 1
            record["returned_bytes"] = SIZE
            record["result"] = "verified"
            return copies[0]
        finally:
            self._inflight = False
