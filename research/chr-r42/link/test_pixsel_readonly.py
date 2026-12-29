"""CHR-R42 fixture validation; no socket/device. Exact upstream WifiTarget."""
import io, json, pathlib, sys, unittest, urllib.error, urllib.parse, zlib
from pixsel_readonly import FixtureReadOnlyClient, Refused, KAICO, INTERNAL, MEDIA_ID, MEDIA_EPOCH, MAX_ROM

SOURCE = pathlib.Path(sys.argv.pop(1))
TOKEN = "a1" * 16
ROM = bytes(range(256)) * 128


class Reply(io.BytesIO):
    def __init__(self, data, headers=None, status=200):
        super().__init__(data)
        self.headers = headers or {}
        self.status = status


class Server:
    def __init__(self, *, backend=KAICO):
        self.backend = backend
        self.present = True
        self.readonly = True
        self.id = "fixture-kaico-A"
        self.epoch = 1
        self.qualification = "fixture"
        self.bound = True
        self.api_version = 1
        self.requests = []
        self.rows = [{"name": "Demo & sample.GBC", "directory": False, "size": len(ROM)},
                     {"name": "GB", "directory": True, "size": 0}]
        self.data = ROM
        self.crc_bad = False
        self.checksum_metadata_bad = False
        self.list_missing = False
        self.swap_after_file = False
        self.raw_list = None
    def media(self):
        return {"backend": self.backend, "present": self.present,
                "read_only": self.readonly, "media_id": self.id, "epoch": self.epoch,
                "qualification": self.qualification}
    def __call__(self, request, timeout=0):
        u = urllib.parse.urlsplit(request.full_url)
        method = request.get_method()
        path = urllib.parse.parse_qs(u.query).get("path", [""])[0]
        self.requests.append((method, u.path, path))
        assert u.netloc == "192.0.2.1"
        if (method, u.path) == ("POST", "/api/session"):
            assert json.loads(request.data) == {"code": "012345"}
            return Reply(json.dumps({"token": TOKEN, "api_version": self.api_version}).encode())
        assert method == "GET" and request.get_header("X-chromagic-token") == TOKEN
        if u.path == "/api/media":
            if self.backend == INTERNAL:
                raise urllib.error.HTTPError(request.full_url, 404, "no extension", {}, None)
            return Reply(json.dumps(self.media()).encode())
        headers = {}
        if self.backend == KAICO:
            if request.get_header("X-pixsel-media-id") != self.id or request.get_header("X-pixsel-media-epoch") != str(self.epoch):
                raise urllib.error.HTTPError(request.full_url, 409, "stale media", {}, None)
            if self.bound:
                headers = {MEDIA_ID: self.id, MEDIA_EPOCH: str(self.epoch)}
        if u.path == "/api/list":
            if self.list_missing:
                raise urllib.error.HTTPError(request.full_url, 404, "absent", {}, None)
            if self.raw_list is not None:
                return Reply(self.raw_list, headers)
            assert path == "/"
            body = "".join(json.dumps(x) + "\n" for x in self.rows).encode()
        elif u.path == "/api/file":
            assert path == "/Demo & sample.GBC"
            body = self.data
            if self.swap_after_file:
                self.epoch += 1
        elif u.path == "/api/checksum":
            assert path == "/Demo & sample.GBC"
            # Simulate server refusing a stale media binding on card swap
            crc = zlib.crc32(self.data) ^ int(self.crc_bad)
            body = json.dumps({"crc32": f"{crc:08x}", "bytes": len(self.data) if not self.checksum_metadata_bad else str(len(self.data))}).encode()
        else:
            raise AssertionError(f"unexpected route {u.path}")
        return Reply(body, headers)


class Tests(unittest.TestCase):
    def client(self, s, backend=KAICO):
        return FixtureReadOnlyClient(SOURCE, s, backend)

    def test_kaico_fixture_list_and_crc_verified_rom(self):
        s = Server()
        c = self.client(s)
        self.assertEqual(c.list_directory(), [("Demo & sample.GBC", False, len(ROM)), ("GB", True, 0)])
        self.assertEqual(c.read_rom("Demo & sample.GBC"), ROM)
        self.assertTrue(all(r[0] == "GET" for r in s.requests[1:]))

    def test_internal_beta40_remains_internal(self):
        s = Server(backend=INTERNAL)
        c = self.client(s, INTERNAL)
        self.assertEqual(c.backend, INTERNAL)
        self.assertIsNone(c.media)
        self.assertEqual(c.read_rom("Demo & sample.GBC"), ROM)
        self.assertFalse(any(r[1] == "/api/media" for r in s.requests))

    def test_internal_beta40_cannot_be_kaico(self):
        s = Server(backend=INTERNAL)
        with self.assertRaises(Refused):
            self.client(s)
        self.assertEqual([r[1] for r in s.requests], ["/api/session", "/api/media"])

    def test_wrong_backend_name_rejected(self):
        s = Server(backend="magic_trick_nor")
        with self.assertRaises(Refused):
            self.client(s)

    def test_media_absent_rejected(self):
        s = Server(); s.present = False
        with self.assertRaises(Refused):
            self.client(s)

    def test_writable_capability_refused(self):
        s = Server(); s.readonly = False
        with self.assertRaises(Refused):
            self.client(s)

    def test_claimed_hardware_not_qualified(self):
        s = Server(); s.qualification = "hardware"
        with self.assertRaises(Refused):
            self.client(s)

    def test_identity_epoch_swap_refused_before_list(self):
        s = Server(); c = self.client(s); s.epoch += 1
        with self.assertRaises(Refused):
            c.list_directory()
        self.assertFalse(any(r[1] == "/api/list" for r in s.requests))

    def test_missing_binding_refused(self):
        s = Server(); c = self.client(s); s.bound = False
        with self.assertRaises(Refused):
            c.list_directory()

    def test_binding_mismatch_refused(self):
        class Changed(Server):
            def __call__(self, request, timeout=0):
                out = super().__call__(request, timeout)
                if urllib.parse.urlsplit(request.full_url).path == "/api/list":
                    out.headers[MEDIA_EPOCH] = "2"
                return out
        c = self.client(Changed())
        with self.assertRaises(Refused):
            c.list_directory()

    def test_identity_missing_after_list_rejected(self):
        class Removed(Server):
            def __call__(self, request, timeout=0):
                out = super().__call__(request, timeout)
                if urllib.parse.urlsplit(request.full_url).path == "/api/list":
                    self.present = False
                return out
        c = self.client(Removed())
        with self.assertRaises(Refused):
            c.list_directory()

    def test_unavailable_is_not_empty(self):
        s = Server(); s.list_missing = True
        c = self.client(s)
        with self.assertRaises(Refused):
            c.list_directory()
        s.list_missing = False; s.rows = []
        self.assertEqual(c.list_directory(), [])

    def test_no_cache_relist(self):
        s = Server(); c = self.client(s)
        self.assertEqual(len(c.list_directory()), 2)
        s.rows = [{"name": "Fresh.gb", "directory": False, "size": 336}]
        self.assertEqual(c.list_directory(), [("Fresh.gb", False, 336)])
        self.assertEqual(sum(r[1] == "/api/list" for r in s.requests), 2)

    def test_invalid_ndjson(self):
        s = Server(); c = self.client(s); s.raw_list = b'{garbled}\n'
        with self.assertRaises(Refused):
            c.list_directory()

    def test_invalid_types_refused(self):
        s = Server(); c = self.client(s); s.rows[0]["directory"] = "false"
        with self.assertRaises(Refused):
            c.list_directory()

    def test_duplicate_casefold_refused(self):
        s = Server(); c = self.client(s)
        s.rows.append({"name": "demo & SAMPLE.gbc", "directory": False, "size": len(ROM)})
        with self.assertRaises(Refused):
            c.list_directory()

    def test_checksum_mismatch_rejected(self):
        s = Server(); c = self.client(s); s.crc_bad = True
        with self.assertRaises(IOError):
            c.read_rom("Demo & sample.GBC")

    def test_checksum_malformed_rejected(self):
        s = Server(); c = self.client(s); s.checksum_metadata_bad = True
        with self.assertRaises(Refused):
            c.read_rom("Demo & sample.GBC")

    def test_rom_size_mismatch(self):
        s = Server(); c = self.client(s); s.rows[0]["size"] += 1
        with self.assertRaises(Refused):
            c.read_rom("Demo & sample.GBC")

    def test_oversize_before_file(self):
        s = Server(); c = self.client(s); s.rows[0]["size"] = MAX_ROM + 1
        with self.assertRaises(Refused):
            c.read_rom("Demo & sample.GBC")
        self.assertFalse(any(r[1] == "/api/file" for r in s.requests))

    def test_traversal_and_save_rejected(self):
        s = Server(); c = self.client(s); n = len(s.requests)
        for name in ("../x.gb", "abc\\x.gb", "/x.gb", "a//b.gb", "x.sav", "a\x00.gb", "a/./b.gb"):
            with self.assertRaises(Refused):
                c.read_rom(name)
        self.assertEqual(len(s.requests), n)

    def test_mutation_methods_refused_at_transport_edge(self):
        s = Server(); c = self.client(s); n = len(s.requests)
        for method, route in (("PUT", "file"), ("POST", "folder"), ("DELETE", "file"), ("POST", "cart/open"), ("GET", "cart/read")):
            with self.assertRaises(Refused):
                c._client._request(method, route, "x.gb")
        self.assertEqual(len(s.requests), n)

    def test_bad_version(self):
        s = Server(); s.api_version = 2
        with self.assertRaises(Refused):
            self.client(s)

    def test_malformed_media_id(self):
        s = Server(); s.id = "x\nHeader"
        with self.assertRaises(Refused):
            self.client(s)

    def test_mid_read_swap(self):
        s = Server(); c = self.client(s); s.swap_after_file = True
        with self.assertRaises(Refused):
            c.read_rom("Demo & sample.GBC")
        self.assertTrue(any(r[1] == "/api/file" for r in s.requests))
        self.assertTrue(any(r[1] == "/api/checksum" for r in s.requests))

    def test_nonstring_media_id(self):
        s = Server(); s.id = 123
        with self.assertRaises(Refused):
            self.client(s)

    def test_unknown_backend_no_requests(self):
        s = Server()
        with self.assertRaises(Refused):
            self.client(s, "unknown")
        self.assertEqual(s.requests, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
