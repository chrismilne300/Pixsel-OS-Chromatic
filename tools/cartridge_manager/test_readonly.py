"""Model-only tests reusing the actual R92 Shiny Relay fixture and bridge."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import readonly
import shiny
import test_shiny


@unittest.skipUnless(os.getenv("PIXSEL_SHINY_TOOLS"), "Pinned Shiny Relay tools required")
class ReadOnlyTests(unittest.TestCase):
    # Reuse the R92 verified fixture without inheriting its test methods.
    setUp = test_shiny.TransferTests.setUp
    def seed(self, path, payload):
        test_shiny._seed(self.d, self.f, path, payload)

    def source(self):
        # The actual upstream SD class runs over the existing mock console.
        c = self.console.open("FAKE", write=False)
        sd = self.b.SD(c)
        p = self.out / "capture"
        p.mkdir()
        sd.backup_save(p)
        sd.initialize()
        self.addCleanup(c.close)
        return sd

    def test_catalogue_and_rom_only(self):
        self.seed("Games/Tetris.gbc", self.rom)
        sd = self.source()
        self.assertIn(readonly.Item("GAMES/Tetris.gbc", len(self.rom)),
                      readonly.catalogue(self.f, sd))
        report = readonly.archive(self.f, sd, "GAMES/Tetris.gbc", self.out/"backup")
        self.assertEqual((self.out/"backup"/"game.gbc").read_bytes(), self.rom)
        self.assertEqual(len(report["files"]), 1)
        self.assertFalse(self.console.armed or self.d.writes)
        self.assertEqual(sd.verify_save(), self.b.digest(self.console.memory))

    def test_rom_save_and_rtc_archive(self):
        self.seed("Games/Short.gbc", self.rom)
        self.seed("GBCSYS/SAVE/Short.srm", self.save)
        self.seed("GBCSYS/SAVE/Short.rtc", b"raw clock")
        sd = self.source()
        report = readonly.archive(self.f, sd, "GAMES/Short.gbc", self.out/"backup")
        self.assertEqual(len(report["files"]), 3)
        self.assertEqual((self.out/"backup"/"game.srm").read_bytes(), self.save)
        self.assertEqual((self.out/"backup"/"game.rtc").read_bytes(), b"raw clock")
        self.assertFalse(self.console.armed or self.d.writes)
        with self.assertRaises(FileExistsError):
            readonly.archive(self.f, sd, "GAMES/Short.gbc", self.out/"backup")

    def test_wrong_save_size_no_publication(self):
        self.seed("Games/Short.gbc", self.rom)
        self.seed("GBCSYS/SAVE/Short.srm", b"bad")
        with self.assertRaisesRegex(ValueError, "Expected"):
            readonly.archive(self.f, self.source(), "GAMES/Short.gbc", self.out/"backup")
        self.assertFalse((self.out/"backup").exists())

    def test_changed_payload_no_publication(self):
        self.seed("Games/Short.gbc", self.rom)
        sd = self.source()
        original = self.f.Fat32.read_file
        counter = 0
        def read_file(fs, path):
            nonlocal counter
            data = original(fs, path)
            counter += 1
            if counter == 2:
                # Alter a non-header byte, preserve mapper/length.
                return data[:-1] + bytes([data[-1] ^ 1])
            return data
        with patch.object(self.f.Fat32, "read_file", read_file):
            with self.assertRaisesRegex(ValueError, "changed"):
                readonly.archive(self.f, sd, "GAMES/Short.gbc", self.out/"backup")
        self.assertFalse((self.out/"backup").exists() or self.d.writes)

    def test_ambiguous_save(self):
        self.seed("Games/Short.gbc", self.rom)
        self.seed("GBCSYS/SAVE/Short.srm", self.save)
        self.seed("GBCSYS/SAVE/Short.sav", self.save)
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            readonly.capture(self.f, self.source(), "GAMES/Short.gbc")
        self.assertFalse(self.d.writes)

    def test_old_card_refused_before_sector_reads(self):
        c = self.console.open("FAKE", write=False)
        sd = self.b.SD(c)
        p = self.out/"capture"
        p.mkdir()
        sd.backup_save(p)
        rpc = c.rpc
        def old_card(op, body=b""):
            if op == 4 and body[0] == 8:
                return b"\x05"
            if op == 4 and body[0] == 17:
                self.fail("Unexpected sector read")
            return rpc(op, body)
        with patch.object(c, "rpc", old_card):
            with self.assertRaisesRegex(self.b.BridgeError, "SD v2"):
                sd.initialize()
        self.assertFalse(c.armed or self.d.writes)

    def test_fat_mirror_mismatch(self):
        self.seed("Games/Short.gbc", self.rom)
        lba = self.d.fat + 547
        block = bytearray(self.d.blocks[lba])
        block[20] ^= 1
        self.d.blocks[lba] = bytes(block)
        with self.assertRaisesRegex(self.f.FatError, "copies disagree"):
            readonly.catalogue(self.f, self.source())
        self.assertFalse(self.d.writes)

    def test_v2_standard_capacity_refused_before_sector_reads(self):
        c = self.console.open("FAKE", write=False)
        sd = self.b.SD(c)
        p = self.out/"capture"
        p.mkdir()
        sd.backup_save(p)
        rpc = c.rpc
        def sdsc(op, body=b""):
            if op == 4 and body[0] == 58:
                return b"\x00\x80\x00\x00\x00"
            if op == 4 and body[0] == 17:
                self.fail("Unexpected sector read")
            return rpc(op, body)
        with patch.object(c, "rpc", sdsc):
            with self.assertRaisesRegex(self.b.BridgeError, "block-addressed"):
                sd.initialize()
        self.assertFalse(c.armed or self.d.writes)

    def test_catalogue_change_refused(self):
        self.seed("Games/Short.gbc", self.rom)
        sd = self.source()
        original = readonly._scan
        count = 0
        def scan(fat, disk):
            nonlocal count
            fs, items, audit = original(fat, disk)
            count += 1
            if count == 2:
                items = items + (readonly.Item("GAMES/Other.gb", 32768),)
            return fs, items, audit
        with patch.object(readonly, "_scan", scan):
            with self.assertRaisesRegex(ValueError, "changed"):
                readonly.catalogue(self.f, sd)
        self.assertFalse(self.d.writes)
