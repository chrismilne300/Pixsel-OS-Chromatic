"""CHR-R43 host-only sector framing. This is NOT Magic Trick firmware protocol.

No serial, socket, device, FPGA or cartridge APIs imported. A provider supplied
by the host fixture harness must read only an immutable test image. Bounds and
CRC detect accidental corruption, not hostile tampering. No hardware unlock.
"""
import struct
import zlib

VERSION = 1
READ = 1
OK = 0
MAGIC_REQUEST = b"PXQ3"
MAGIC_REPLY = b"PXR3"
SECTOR = 512
MAX_U32 = (1 << 32) - 1
MAX_U64 = (1 << 64) - 1
# magic, version, type, status/reserved, fixture id, epoch, serial, lba, length
HEADER = struct.Struct(">4sBBH16sQQIH")
CRC = struct.Struct(">I")
REQUEST_SIZE = HEADER.size + CRC.size
REPLY_SIZE = HEADER.size + SECTOR + CRC.size

class BridgeError(RuntimeError):
    """Terminal bridge failure; create fresh fixture session to retry."""

def _uint(n, bits, name, minimum=0):
    if type(n) is not int or not minimum <= n < (1 << bits):
        raise BridgeError("invalid " + name)
    return n

def _media(media_id):
    if type(media_id) is not bytes or len(media_id) != 16 or not any(media_id):
        raise BridgeError("invalid fixture id")
    return media_id

def _encode(magic, media, epoch, seq, lba, payload):
    h = HEADER.pack(magic, VERSION, READ, OK, media, epoch, seq, lba, len(payload)) + payload
    return h + CRC.pack(zlib.crc32(h) & MAX_U32)

def _decode(packet, magic, payload_len):
    if type(packet) is not bytes or len(packet) != HEADER.size + payload_len + CRC.size:
        raise BridgeError("frame type/length")
    if zlib.crc32(packet[:-CRC.size]) & MAX_U32 != CRC.unpack_from(packet, len(packet)-CRC.size)[0]:
        raise BridgeError("frame CRC")
    m, v, op, status, media, epoch, seq, lba, length = HEADER.unpack_from(packet)
    if (m, v, op, status, length) != (magic, VERSION, READ, OK, payload_len):
        raise BridgeError("frame type/version/status/size")
    _media(media)
    _uint(epoch, 64, "epoch", 1)
    _uint(seq, 64, "sequence", 1)
    return (media, epoch, seq, lba), packet[HEADER.size:-CRC.size]

class FixtureSession:
    """One synchronous, serialized session; only 'fixture' is accepted.

    The provider must be a host test-fixture callable, never a device opener.
    A provider exception or malformed request invalidates the entire session.
    """
    def __init__(self, media_id, epoch, last_lba, provider, *, qualification="fixture"):
        if qualification != "fixture":
            raise BridgeError("physical backend forbidden")
        self._media_id = _media(media_id)
        self._epoch = _uint(epoch, 64, "epoch", 1)
        self._last_lba = _uint(last_lba, 32, "last_lba")
        if not callable(provider):
            raise BridgeError("invalid fixture provider")
        self._provider = provider
        self._expected = 1
        self._closed = False
        self.provider_calls = 0
        self.successful_reads = 0
    @property
    def media_id(self):
        return self._media_id
    @property
    def epoch(self):
        return self._epoch
    @property
    def last_lba(self):
        return self._last_lba
    @property
    def closed(self):
        return self._closed
    def close(self):
        self._closed = True
    def exchange(self, packet):
        if self._closed:
            raise BridgeError("session closed")
        try:
            identity, _ = _decode(packet, MAGIC_REQUEST, 0)
            media, epoch, seq, lba = identity
            if (media, epoch, seq) != (self.media_id, self.epoch, self._expected):
                raise BridgeError("stale/replayed/out-of-order request")
            if lba > self.last_lba:
                raise BridgeError("LBA out of bounds")
            self.provider_calls += 1
            sector = self._provider(lba)
            if type(sector) is not bytes or len(sector) != SECTOR:
                raise BridgeError("invalid provider sector")
            self.successful_reads += 1
            # Explicitly never wrap serials. Last valid one completes; close.
            if seq == MAX_U64:
                self.close()
            else:
                self._expected += 1
            return _encode(MAGIC_REPLY, media, epoch, seq, lba, sector)
        except Exception as exc:
            self.close()
            raise BridgeError("fixture session aborted") from exc

class SectorClient:
    """One session and one in-flight request, with no retries after any fault.

    exchange allows host-test fault injection only; default calls same process
    fixture server. Cannot be attached to a physical backend through this API.
    """
    def __init__(self, session, exchange=None):
        if type(session) is not FixtureSession or session.closed:
            raise BridgeError("live fixture session required")
        if exchange is not None and not callable(exchange):
            raise BridgeError("invalid fixture exchange")
        self._session = session
        self._media = (session.media_id, session.epoch)
        self._last_lba = session.last_lba
        self._exchange = session.exchange if exchange is None else exchange
        self._seq = 1
        self._closed = False
        self.calls = 0
        self.successful_reads = 0
    @property
    def closed(self):
        return self._closed
    def close(self):
        self._closed = True
        self._session.close()
    def read(self, lba):
        if self._closed:
            raise BridgeError("client closed")
        try:
            _uint(lba, 32, "LBA")
            if lba > self._last_lba:
                raise BridgeError("LBA out of bounds")
            identity = (*self._media, self._seq, lba)
            request = _encode(MAGIC_REQUEST, *identity, b"")
            self.calls += 1
            reply = self._exchange(request)
            reply_identity, payload = _decode(reply, MAGIC_REPLY, SECTOR)
            if reply_identity != identity:
                raise BridgeError("stale/mismatched reply")
            self.successful_reads += 1
            if self._seq == MAX_U64:
                self.close()
            else:
                self._seq += 1
            return payload
        except Exception as exc:
            self.close()
            raise BridgeError("fixture client aborted; no retry") from exc
