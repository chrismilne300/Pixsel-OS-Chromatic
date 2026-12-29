#!/usr/bin/env python3
"""Deterministic host-only unit tests of the CHR-R43 sector framing."""
import struct
import unittest
import zlib
import sector_bridge as sb

MEDIA = b"0123456789abcdef"
OTHER = b"fedcba9876543210"
EPOCH = 293
LBA_MAX = 0xffffffff
def sample(lba):
    return bytes((lba + i) & 255 for i in range(512))
def seal(data):
    return data + sb.CRC.pack(zlib.crc32(data) & LBA_MAX)
def packet(seq=1, lba=7, media=MEDIA, epoch=EPOCH):
    return sb._encode(sb.MAGIC_REQUEST, media, epoch, seq, lba, b"")
def reply(seq=1, lba=7, media=MEDIA, epoch=EPOCH):
    return sb._encode(sb.MAGIC_REPLY, media, epoch, seq, lba, sample(lba))
def session(provider=sample, last=LBA_MAX, **kwargs):
    return sb.FixtureSession(MEDIA, EPOCH, last, provider, **kwargs)
def replace(frame, offset, val, recalc=True):
    data = bytearray(frame[:-4])
    data[offset] = val
    return seal(data) if recalc else bytes(data)+frame[-4:]

class Tests(unittest.TestCase):
    def test_roundtrip_multiple_sectors_high_lba_and_repeat(self):
        s = session()
        c = sb.SectorClient(s)
        for lba in (0, 7, 7, 65535, 65536, LBA_MAX):
            self.assertEqual(c.read(lba), sample(lba))
        self.assertEqual((c.calls,c.successful_reads,s.provider_calls,s.successful_reads),(6,6,6,6))
    def test_wire_endianness_and_lengths(self):
        p=packet(lba=0x10203040,seq=0x0102030405060708)
        self.assertEqual(len(p), 50)
        self.assertEqual(p[24:32], struct.pack(">Q",EPOCH))
        self.assertEqual(p[32:40], b"\x01\x02\x03\x04\x05\x06\x07\x08")
        self.assertEqual(p[40:44], b"\x10\x20\x30\x40")
        self.assertEqual(len(reply()),562)
    def test_nonfixture_constructor_refusal(self):
        for q in ("physical","kaico","magic-trick","internal_sd","hardware",None):
            with self.subTest(q=q), self.assertRaises(sb.BridgeError):
                session(qualification=q)
    def test_invalid_metadata(self):
        for mid, epoch, last in ((b"x",1,0),(bytes(16),1,0),(MEDIA,0,0),(MEDIA,True,0),(MEDIA,1,-1),(MEDIA,1,1<<32),(MEDIA,1,True),(MEDIA,1<<64,0)):
            with self.subTest(mid=mid,epoch=epoch,last=last), self.assertRaises(sb.BridgeError):
                sb.FixtureSession(mid,epoch,last,sample)
    def test_media_metadata_not_mutable_via_public_api(self):
        s=session()
        for name,value in (("media_id",OTHER),("epoch",EPOCH+1),("last_lba",17)):
            with self.subTest(name=name), self.assertRaises(AttributeError):
                setattr(s,name,value)
    def test_client_refuses_bad_lb_as_no_exchange(self):
        for lba in (-1, 1<<32, True, 3.5, "7", 16):
            s=session(last=15)
            c=sb.SectorClient(s)
            with self.subTest(lba=lba), self.assertRaises(sb.BridgeError):
                c.read(lba)
            self.assertTrue(s.closed)
            self.assertEqual((s.provider_calls,c.calls),(0,0))
    def test_server_refuses_out_of_geometry(self):
        s=session(last=15)
        with self.assertRaises(sb.BridgeError): s.exchange(packet(lba=16))
        self.assertTrue(s.closed)
        self.assertEqual(s.provider_calls,0)
    def test_bad_request_crc_lengths_type(self):
        p=packet()
        for bad in (p[:-1], p+b"x", bytearray(p), replace(p,40,1,False)):
            s=session()
            with self.subTest(badlen=len(bad)), self.assertRaises(sb.BridgeError):
                s.exchange(bad)
            self.assertTrue(s.closed)
            self.assertEqual(s.provider_calls,0)
    def test_invalid_request_fields_with_valid_crc(self):
        for off,val in ((0,0),(4,2),(5,2),(6,1),(44,1)):
            s=session()
            with self.subTest(off=off), self.assertRaises(sb.BridgeError):
                s.exchange(replace(packet(),off,val))
            self.assertEqual(s.provider_calls,0)
    def test_wrong_identity_sequence(self):
        for p in (packet(media=OTHER), packet(epoch=EPOCH+1), packet(seq=2), packet(seq=0)):
            s=session()
            with self.assertRaises(sb.BridgeError): s.exchange(p)
            self.assertEqual(s.provider_calls,0)
    def test_duplicate_request_refuses_without_second_provider_call(self):
        s=session()
        self.assertEqual(s.exchange(packet()),reply())
        with self.assertRaises(sb.BridgeError):s.exchange(packet())
        with self.assertRaises(sb.BridgeError):s.exchange(packet(seq=2))
        self.assertEqual(s.provider_calls,1)
    def test_replayed_response_refused(self):
        s=session()
        original=reply()
        c=sb.SectorClient(s, lambda req: original)
        self.assertEqual(c.read(7),sample(7))
        with self.assertRaises(sb.BridgeError):c.read(7)
        self.assertTrue(s.closed)
    def test_response_identity_rejects_lba_seq_media_epoch(self):
        for bad in (reply(seq=2),reply(lba=8),reply(media=OTHER),reply(epoch=EPOCH+1)):
            s=session()
            c=sb.SectorClient(s,lambda p:bad)
            with self.assertRaises(sb.BridgeError):c.read(7)
            self.assertTrue(c.closed)
            self.assertEqual(c.successful_reads,0)
    def test_response_bounds_crc_and_fields(self):
        r=reply()
        mutations=(r[:-1],r+b"x",bytearray(r),replace(r,100,0xff,False),
                   replace(r,4,2),replace(r,5,2),replace(r,7,1),replace(r,44,1))
        for bad in mutations:
            s=session()
            c=sb.SectorClient(s,lambda p:bad)
            with self.assertRaises(sb.BridgeError):c.read(7)
            self.assertTrue(c.closed)
            self.assertEqual(c.successful_reads,0)
    def test_provider_partial_sector_never_released(self):
        for value in (b"",bytes(511),bytes(513),bytearray(512),None):
            s=session(lambda _:value)
            c=sb.SectorClient(s)
            with self.assertRaises(sb.BridgeError):c.read(7)
            self.assertTrue(s.closed)
            self.assertEqual((c.calls,c.successful_reads,s.provider_calls,s.successful_reads),(1,0,1,0))
            with self.assertRaises(sb.BridgeError):c.read(7)
            self.assertEqual(s.provider_calls,1)
    def test_timeout_after_read_has_no_retry(self):
        s=session()
        def lose_response(req):
            s.exchange(req)
            raise TimeoutError("injected post-read timeout")
        c=sb.SectorClient(s,lose_response)
        with self.assertRaises(sb.BridgeError):c.read(7)
        with self.assertRaises(sb.BridgeError):c.read(7)
        self.assertEqual((c.calls,c.successful_reads,s.provider_calls),(1,0,1))
    def test_provider_error_latches(self):
        def fail(_):raise OSError("fixture read interrupted")
        s=session(fail)
        c=sb.SectorClient(s)
        with self.assertRaises(sb.BridgeError):c.read(7)
        with self.assertRaises(sb.BridgeError):c.read(7)
        self.assertEqual(s.provider_calls,1)
    def test_sequence_exhaustion_no_wrap(self):
        s=session()
        c=sb.SectorClient(s)
        s._expected=c._seq=sb.MAX_U64 # setup test at theoretical final serial
        self.assertEqual(c.read(7),sample(7))
        self.assertTrue(s.closed)
        self.assertTrue(c.closed)
        with self.assertRaises(sb.BridgeError):c.read(7)
        self.assertEqual(s.provider_calls,1)
    def test_client_close_and_closed_server_reuse(self):
        s=session()
        c=sb.SectorClient(s)
        c.close()
        with self.assertRaises(sb.BridgeError):c.read(7)
        with self.assertRaises(sb.BridgeError):sb.SectorClient(s)
        self.assertEqual(s.provider_calls,0)
    def test_physicalish_provider_not_a_session(self):
        with self.assertRaises(sb.BridgeError):sb.SectorClient(object())

if __name__=="__main__":
    unittest.main(verbosity=2)
