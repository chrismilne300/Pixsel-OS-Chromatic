"""Offline validator of *recorded* Cart Clinic packets. No device I/O.
Only fixed ROM map, no mapper/aperture operations. No packet sender.
A passing receipt is a capture consistency check, not hardware attestation.
"""
import hashlib
import struct

SIZE = 0x8000
FRAME = struct.Struct("<BHB")
READ = 2
OWNER_SHA = "2c320166c84b4ae43b263da26b30e1429f817152ce5b9b4a1c77ce8f27e295cd"

class Invalid(ValueError):
    pass

def decode(requests: bytes, replies: bytes) -> bytes:
    if type(requests) is not bytes or type(replies) is not bytes:
        raise Invalid("capture must be immutable bytes")
    if len(requests) != SIZE * FRAME.size or len(replies) != len(requests):
        raise Invalid("incomplete or excess capture")
    out = bytearray(SIZE)
    for i, (q, r) in enumerate(zip(FRAME.iter_unpack(requests), FRAME.iter_unpack(replies))):
        if q != (READ, i, 0):
            raise Invalid(f"not fixed-map read at index {i}")
        if r[:2] != (READ, i):
            raise Invalid(f"wrong full response echo at index {i}")
        out[i] = r[2]
    return bytes(out)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def compare(first, second, reference):
    if type(reference) is not bytes or len(reference) != SIZE:
        raise Invalid("reference must be exact 32 KiB capture")
    a, b = decode(*first), decode(*second)
    if a != b:
        raise Invalid("two capture maps differ")
    if len(set(a)) < 2:
        raise Invalid("constant map is not useful evidence")
    differences = [i for i, (x,y) in enumerate(zip(a, reference)) if x != y]
    return {
        "capture_bytes": len(a),
        "capture_sha256": digest(a),
        "reference_sha256": digest(reference),
        "reference_is_pinned_owner_capture": digest(reference) == OWNER_SHA,
        "matches_reference": not differences,
        "different_byte_count": len(differences),
        "first_different_offset": differences[0] if differences else None,
        "lower_bank_matches": a[:0x4000] == reference[:0x4000],
        "upper_bank_matches": a[0x4000:] == reference[0x4000:],
        "actual_hardware_attested": False,
        "recovery_image_qualified": False,
        "sd_controller_qualified": False,
    }
