import os
import unittest
from unittest.mock import patch

import readonly_session as session
import test_shiny


@unittest.skipUnless(os.getenv("PIXSEL_SHINY_TOOLS"), "Pinned Shiny Relay tools required")
class SessionTests(unittest.TestCase):
    setUp = test_shiny.TransferTests.setUp

    def prepare(self, write=False):
        # Non-Pokemon fixture; independently established full SRAM reference.
        self.console.memory[:] = bytes(range(256))*512
        reference = bytes(self.console.memory)
        test_shiny._seed(self.d, self.f, "Games/Short.gbc", self.rom)
        bridge = self.console.open("FAKE", write=write)
        return bridge, reference

    def test_generic_catalogue_and_backup(self):
        b, ref = self.prepare()
        result, receipt = session.run(self.b, self.f, b, ref, self.out/"session",
                                      rom_path="GAMES/Short.gbc")
        self.assertEqual(result[1]["GAMES/Short.gbc"], self.rom)
        self.assertFalse(receipt["first_capture"]["pokemon_save_valid"])
        self.assertTrue(receipt["exit_confirmed"] and self.console.closed)
        self.assertEqual((self.out/"session"/"everdrive-save-memory-after.bin").read_bytes(), ref)
        self.assertFalse(self.console.armed or self.d.writes)

    def test_wrong_reference_no_sd_or_exit(self):
        b, ref = self.prepare()
        with self.assertRaisesRegex(ValueError, "differs"):
            session.run(self.b, self.f, b, bytes(131072), self.out/"session")
        self.assertFalse(self.console.initialized or self.console.closed or self.d.writes)
        self.assertEqual((self.out/"session"/"everdrive-save-memory-1.bin").read_bytes(), ref)

    def test_write_capability_and_bad_reference_refused(self):
        b, ref = self.prepare(write=True)
        with self.assertRaisesRegex(ValueError, "read-only"):
            session.run(self.b, self.f, b, ref, self.out/"session")
        with self.assertRaisesRegex(ValueError, "128 KiB"):
            session.run(self.b, self.f, b, b"x", self.out/"session")
        self.assertFalse((self.out/"session").exists())

    def test_post_read_mismatch_no_exit(self):
        b, ref = self.prepare()
        original = session.readonly.catalogue
        def change(*args):
            result = original(*args)
            self.console.memory[0] ^= 1
            return result
        with patch.object(session.readonly, "catalogue", change):
            with self.assertRaisesRegex(ValueError, "SRAM changed"):
                session.run(self.b, self.f, b, ref, self.out/"session")
        self.assertFalse(self.console.closed or self.d.writes)
        self.assertNotEqual((self.out/"session"/"everdrive-save-memory-after.bin").read_bytes(), ref)

    def test_exit_failure_no_success(self):
        b, ref = self.prepare()
        with patch.object(b, "close", side_effect=RuntimeError("exit lost")):
            with self.assertRaisesRegex(RuntimeError, "exit lost"):
                session.run(self.b, self.f, b, ref, self.out/"session")
        self.assertFalse(self.console.closed or self.d.writes)

    def test_rpc_refuses_write_arm_and_other_commands(self):
        b, _ = self.prepare()
        guard = session.ReadBridge(b)
        with patch.object(b, "rpc", side_effect=AssertionError("forwarded")):
            for op, body in ((5, b"BACKUPDONE1!!"), (4, bytes([24])+bytes(5)),
                             (4, bytes([17])+bytes(519)), (255, b""),
                             (2, b"\x00\x01"), (3, b"x")):
                with self.assertRaisesRegex(ValueError, "refused"):
                    guard.rpc(op, body)
