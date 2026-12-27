#!/usr/bin/env python3
"""CHR-R01 host-only fixture: explicitly no USB, serial, network or device access.
Usage: python3 chr_r01_offline_probe.py --self-test
"""
import argparse
import hashlib
import struct

READ_CART = 0x02
WRITE_CART = 0x03
PROGRAM_FLASH = 0x04


def decode_read_reply(request: bytes, reply: bytes) -> int:
    if len(request) != 4 or len(reply) != 4:
        raise ValueError('Cart Clinic packets must be exactly four bytes')
    if request[0] != READ_CART or request[3] != 0:
        raise ValueError('not a canonical read-only request')
    addr = int.from_bytes(request[1:3], 'little')
    if addr > 0xBFFF:
        raise ValueError('cartridge address outside permitted range')
    if reply[:3] != request[:3]:
        raise ValueError('reply command/address mismatch')
    return reply[3]


def make_read_request(addr: int) -> bytes:
    if not (0 <= addr <= 0xBFFF):
        raise ValueError('cartridge address outside permitted range')
    return struct.pack('<BHB', READ_CART, addr, 0)


def inspect_sector(sector: bytes):
    if len(sector) != 512:
        raise ValueError('sector length must be exactly 512')
    sig = sector[510:512] == b'\x55\xaa'
    bps = int.from_bytes(sector[11:13], 'little')
    spc = sector[13]
    reserved = int.from_bytes(sector[14:16], 'little')
    fats = sector[16]
    return dict(signature_55aa=sig, bytes_per_sector=bps,
                sectors_per_cluster=spc, reserved_sectors=reserved,
                fat_count=fats, sha256=hashlib.sha256(sector).hexdigest())


def self_test():
    assert make_read_request(0xBD00) == b'\x02\x00\xbd\x00'
    assert decode_read_reply(make_read_request(0xBD00), b'\x02\x00\xbd\xa5') == 0xA5
    for invalid in [b'\x03\x00\xbd\x00', b'\x04\x00\xbd\x00']:
        try:
            decode_read_reply(invalid, b'\x02\x00\xbd\x00')
            raise AssertionError('write opcode accepted')
        except ValueError:
            pass
    for addr in [-1, 0xC000, 0x10000]:
        try:
            make_read_request(addr)
            raise AssertionError('out-of-range address accepted')
        except ValueError:
            pass
    try:
        decode_read_reply(make_read_request(0xBD00), b'\x02\x01\xbd\x00')
        raise AssertionError('mismatched reply accepted')
    except ValueError:
        pass
    s = bytearray(512)
    s[11:13] = struct.pack('<H', 512)
    s[13] = 8
    s[14:16] = struct.pack('<H', 32)
    s[16] = 2
    s[510:512] = b'\x55\xaa'
    meta = inspect_sector(bytes(s))
    assert meta['signature_55aa'] and meta['bytes_per_sector'] == 512
    assert meta['sectors_per_cluster'] == 8 and meta['reserved_sectors'] == 32
    print('CHR-R01 OFFLINE SELF-TEST PASS (synthetic packets and synthetic sector only)')
    print('fixture_sha256=' + meta['sha256'])
    print('physical_usb=NOT_TESTED cartridge=NOT_TOUCHED firmware=NOT_TOUCHED')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true', required=True)
    p.parse_args()
    self_test()


if __name__ == '__main__':
    main()
