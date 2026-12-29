"""CHR-R46 host-only adapter seam, not a Kaico driver or physical transport."""
from dataclasses import dataclass
from binascii import crc_hqx
from hashlib import sha256

class Rejected(RuntimeError):
    pass

@dataclass(frozen=True)
class Observation:
    lba: int
    status: int
    cursor: int
    data: bytes
    wire_crc: bytes | None

class SectorGate:
    """Fail closed on any inconsistent result, including missing wire CRC.
    The stock R45 capture does not yet supply this interface. No retries or
    cleanup commands are issued; a failed stream requires independent recovery.
    """
    def __init__(self, provider, last, reference, *, qualification="fixture"):
        if qualification != "fixture":
            raise Rejected("physical backend not qualified")
        if type(last) is not int or not 0 <= last < 0xffffffff:
            raise Rejected("unsupported capacity")
        if not callable(provider):
            raise Rejected("provider")
        if type(reference) is not dict or 0 not in reference or any(
                type(k) is not int or not 0 <= k <= last or
                type(v) is not str or len(v) != 64 or
                any(c not in "0123456789abcdef" for c in v)
                for k,v in reference.items()):
            raise Rejected("independent MBR reference required")
        self._provider = provider
        self._last = last
        self._ref = dict(reference)
        self.closed = False
        self.attempts = 0
        self.accepted = 0
        self.trace = []
        self.error = None
    def read(self, lba):
        if self.closed:
            raise Rejected("terminal; do not reuse cursor")
        try:
            if type(lba) is not int or not 0 <= lba <= self._last:
                raise Rejected("LBA bounds")
            if self.accepted == 0 and lba != 0:
                raise Rejected("MBR first")
            self.attempts += 1
            r = self._provider(lba)
            if type(r) is not Observation or type(r.status) is not int or r.status != 0:
                raise Rejected("read status")
            if type(r.lba) is not int or r.lba != lba:
                raise Rejected("LBA mismatch")
            if type(r.cursor) is not int or r.cursor != lba + 1:
                raise Rejected("cursor mismatch")
            if type(r.data) is not bytes or len(r.data) != 512:
                raise Rejected("sector length")
            if type(r.wire_crc) is not bytes or len(r.wire_crc) != 2:
                raise Rejected("missing wire CRC")
            if crc_hqx(r.data,0) != int.from_bytes(r.wire_crc,"big"):
                raise Rejected("wire CRC mismatch")
            digest = sha256(r.data).hexdigest()
            if lba in self._ref and digest != self._ref[lba]:
                raise Rejected("independent sector mismatch")
            self.trace.append({"lba":lba,"sha256":digest})
            self.accepted += 1
            return r.data
        except Exception as e:
            self.closed = True
            self.error = str(e)
            raise Rejected("terminal: "+self.error) from e
