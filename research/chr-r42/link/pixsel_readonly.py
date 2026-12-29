"""CHR-R42 offline Pixsel Link read-only routing contract.

Uses exact Magic Trick beta.40 WifiTarget (only audited class defs).
The only I/O path is an injected fixture callback; no network opener fallback.
The Kaico media capability and binding headers are a proposed extension, not
upstream Magic Trick firmware. This module cannot qualify real hardware.
"""
import ast
import hashlib
import io
import ipaddress
import json
import pathlib
import re
import types
import urllib.parse
import urllib.request
import urllib.error
import zlib

PIN = "4fc52915ef4a624667d9b08b0eb717f54f165163"
ADDRESS = "192.0.2.1"  # TEST-NET-1, fixture transport only.
MAX_ROWS = 4096
MAX_JSON = 65536
MAX_LIST = 1024 * 1024
MAX_ROM = 8 * 1024 * 1024
MEDIA_ID = "X-Pixsel-Media-Id"
MEDIA_EPOCH = "X-Pixsel-Media-Epoch"
KAICO = "kaico_sd"
INTERNAL = "chromatic_internal_sd"


class Refused(RuntimeError):
    """Failed closed, no list/read data can be published."""


def strict_json(data):
    def unique_pairs(items):
        obj = {}
        for k, v in items:
            if k in obj:
                raise Refused("duplicate JSON key")
            obj[k] = v
        return obj
    try:
        return json.loads(data, object_pairs_hook=unique_pairs)
    except (UnicodeError, ValueError, TypeError) as exc:
        raise Refused("invalid JSON") from exc


def valid_path(rel, *, allow_root=False):
    if type(rel) is not str or len(rel.encode("utf-8")) > 255:
        raise Refused("invalid/bounded path")
    if rel == "" and allow_root:
        return rel
    if any(ord(ch) < 32 or ord(ch) == 127 or ch in '\\:*?"<>|' for ch in rel):
        raise Refused("unsafe path characters")
    if any(part in ("", ".", "..") or part.endswith((" ", "."))
           or part.startswith(".") for part in rel.split("/")):
        raise Refused("unsafe path components")
    return rel


def parse_list(data):
    rows, seen = [], set()
    for line in data.splitlines():
        if not line.strip():
            continue
        if len(rows) >= MAX_ROWS:
            raise Refused("too many list rows")
        row = strict_json(line)
        if not isinstance(row, dict) or set(row) != {"name", "directory", "size"}:
            raise Refused("invalid directory row")
        name, directory, size = row["name"], row["directory"], row["size"]
        # Magic Trick may expose dotfiles. Reject (rather than silently display
        # a partial list), documented narrow fixture profile.
        valid_path(name)
        if "/" in name or name.casefold() in seen:
            raise Refused("ambiguous directory entry")
        if type(directory) is not bool or type(size) is not int or size < 0 or size > 0xffffffff:
            raise Refused("invalid directory metadata")
        if directory and size != 0:
            raise Refused("nonzero directory size")
        seen.add(name.casefold())
        rows.append(row)
    return rows


class Guard:
    """Injected HTTP fixture transport and strict response gate."""
    def __init__(self, transport):
        if not callable(transport):
            raise Refused("fixture transport required")
        self.transport = transport
        self.media = None
        self.token = None
        self.profile = None

    def __call__(self, request, timeout=0):
        u = urllib.parse.urlsplit(request.full_url)
        method = request.get_method()
        route = u.path
        if u.scheme != "http" or u.netloc != ADDRESS or u.fragment:
            raise Refused("fixture address refused")
        data = request.data
        query = urllib.parse.parse_qs(u.query, strict_parsing=True) if u.query else {}
        if (method, route) == ("POST", "/api/session"):
            if self.token is not None or query or set(strict_json(data)) != {"code"}:
                raise Refused("invalid session initiation")
            limit = MAX_JSON
        elif method == "GET" and route in ("/api/media", "/api/list", "/api/file", "/api/checksum"):
            if data is not None or not self.token or request.get_header("X-chromagic-token") != self.token:
                raise Refused("missing auth/wrong request body")
            if route == "/api/media":
                if query or self.profile != KAICO:
                    raise Refused("media capability only for proposed Kaico endpoint")
                limit = MAX_JSON
            else:
                if set(query) != {"path"} or len(query["path"]) != 1:
                    raise Refused("invalid path query")
                p = query["path"][0]
                if not p.startswith("/"):
                    raise Refused("path lacks root")
                valid_path(p[1:], allow_root=(route == "/api/list"))
                if route in ("/api/file", "/api/checksum") and not p.lower().endswith((".gb", ".gbc")):
                    raise Refused("only GB/GBC ROM payloads")
                if self.profile == KAICO:
                    if self.media is None:
                        raise Refused("no qualified fixture media")
                    request.add_header(MEDIA_ID, self.media["media_id"])
                    request.add_header(MEDIA_EPOCH, str(self.media["epoch"]))
                elif self.profile != INTERNAL:
                    raise Refused("unidentified backend")
                limit = MAX_LIST if route == "/api/list" else MAX_ROM if route == "/api/file" else MAX_JSON
        else:
            raise Refused("mutation route blocked")
        # Response identity is required before consuming content; no partial
        # publication. Upstream Magic Trick does not emit these headers.
        try:
            with self.transport(request, timeout=timeout) as response:
                if getattr(response, "status", 200) != 200:
                    raise Refused("non-200 fixture response")
                if self.profile == KAICO and route not in ("/api/session", "/api/media"):
                    headers = getattr(response, "headers", {})
                    if headers.get(MEDIA_ID) != self.media["media_id"] or headers.get(MEDIA_EPOCH) != str(self.media["epoch"]):
                        raise Refused("media changed or binding missing")
                body = response.read(limit + 1)
        except urllib.error.HTTPError as exc:
            # The exact upstream target silently returns [] for a 404 listing.
            # Preserve missing media vs authentic empty by failing closed here.
            raise Refused(f"fixture HTTP error {exc.code}") from exc
        if len(body) > limit:
            raise Refused("bounded response exceeded")
        if route == "/api/session":
            obj = strict_json(body)
            if not isinstance(obj, dict) or type(obj.get("token")) is not str or not re.fullmatch(r"[0-9a-f]{32}", obj["token"]) or type(obj.get("api_version")) is not int or obj["api_version"] != 1:
                raise Refused("session format/version refused")
            self.token = obj["token"]
        elif route == "/api/list":
            parse_list(body)
        elif route == "/api/checksum":
            obj = strict_json(body)
            if not isinstance(obj, dict) or type(obj.get("crc32")) is not str or not re.fullmatch(r"[0-9a-fA-F]{8}", obj["crc32"]) or type(obj.get("bytes")) is not int or not 0 <= obj["bytes"] <= MAX_ROM:
                raise Refused("checksum metadata refused")
        return io.BytesIO(body)


def load_exact(source, guard):
    raw = pathlib.Path(source).read_bytes()
    if hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != PIN:
        raise Refused("upstream Git blob does not match pin")
    classes = {"Target", "WifiTarget", "WifiError", "SaveStorageUnavailable"}
    constants = {"WIFI_SPEED", "LIST_TIMEOUT"}
    nodes = [n for n in ast.parse(raw.decode()).body if
             (isinstance(n, ast.ClassDef) and n.name in classes) or
             (isinstance(n, ast.Assign) and all(isinstance(t, ast.Name) and t.id in constants for t in n.targets))]
    proxy = types.SimpleNamespace(parse=urllib.parse, error=urllib.error,
        request=types.SimpleNamespace(Request=urllib.request.Request, urlopen=guard))
    ns = {"re": re, "json": json, "urllib": proxy, "zlib": zlib}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "pinned beta40 library.py", "exec"), ns)
    return ns["WifiTarget"]


class FixtureReadOnlyClient:
    """Do not publish/return ROM list unless selected backend is explicit.

    Internal beta40 selection is source-descriptive, NOT independently
    attested media identity and cannot be presented as Kaico. KAICO requests
    require an explicit fixture capability + identity/epoch binding; same
    profile with a real card is not implemented by this module.
    """
    def __init__(self, source, transport, backend, code="012345"):
        if backend not in (KAICO, INTERNAL):
            raise Refused("explicit backend required")
        if not re.fullmatch(r"[0-9]{6}", code):
            raise Refused("invalid pairing code")
        self._guard = Guard(transport)
        self._guard.profile = backend
        cls = load_exact(source, self._guard)
        self._client = cls(ADDRESS, code)
        self.backend = backend
        self.media = None
        if backend == KAICO:
            self.media = self._discover()
            self._guard.media = self.media

    def _discover(self):
        media = strict_json(self._client._request("GET", "media"))
        if not isinstance(media, dict) or media.get("backend") != KAICO or media.get("present") is not True or media.get("read_only") is not True or media.get("qualification") != "fixture":
            raise Refused("Kaico fixture not present/read-only")
        if type(media.get("media_id")) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", media["media_id"]) or type(media.get("epoch")) is not int or not 1 <= media["epoch"] <= 0x7fffffff:
            raise Refused("invalid media identity/epoch")
        return media

    def _fresh(self):
        if self.backend == KAICO:
            if self._discover() != self.media:
                raise Refused("media changed/disappeared; open new fixture session")

    def list_directory(self, rel=""):
        valid_path(rel, allow_root=True)
        self._fresh()
        self._client.forget(rel)   # upstream Target.list caches; R42 requires fresh read
        rows = self._client.list(rel)
        self._fresh()
        return rows

    def read_rom(self, rel):
        valid_path(rel)
        if not rel.lower().endswith((".gb", ".gbc")):
            raise Refused("only GB/GBC ROM payloads")
        parent, _, name = rel.rpartition("/")
        rows = self.list_directory(parent)
        matches = [(n, d, size) for n, d, size in rows if n == name and not d]
        if len(matches) != 1 or not 0 < matches[0][2] <= MAX_ROM:
            raise Refused("ROM missing or unsupported size")
        self._fresh()
        data = self._client.read(rel)  # exact upstream CRC and size readback
        if len(data) != matches[0][2]:
            raise Refused("ROM listing size mismatch")
        self._fresh()
        return data
