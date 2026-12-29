"""CHR-R41: exercise unmodified upstream client classes against an in-memory HTTP model.
No network sockets, no real device, no mutation routes permitted.
"""
import ast, io, json, pathlib, re, urllib.error, urllib.parse, urllib.request, zlib

SOURCE = pathlib.Path(__file__).parent / "installer/library.py"
tree = ast.parse(SOURCE.read_text())
classes = {"Target", "WifiTarget", "WifiError", "SaveStorageUnavailable"}
constants = {"WIFI_SPEED", "LIST_TIMEOUT"}
nodes = [n for n in tree.body if (isinstance(n, ast.ClassDef) and n.name in classes)
         or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in constants for t in n.targets))]
ns = {"json": json, "re": re, "urllib": urllib, "zlib": zlib}
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), "exec"), ns)
fixture = bytes(range(256)) * 5
calls, failures = [], []
mode = {"missing": False, "bad_crc": False}
def fake_open(request, timeout=0):
    url = urllib.parse.urlsplit(request.full_url)
    assert url.netloc == "192.0.2.1"   # reserved documentation address: never contacted
    route = url.path
    method = request.get_method()
    path = urllib.parse.parse_qs(url.query).get("path", [""])[0]
    calls.append((method, route, path))
    if route == "/api/session":
        assert method == "POST" and json.loads(request.data) == {"code": "012345"}
        return io.BytesIO(b'{"token":"fixture-token","api_version":1}')
    assert method == "GET" and request.get_header("X-chromagic-token") == "fixture-token"
    if route == "/api/list":
        if mode["missing"]:
            raise urllib.error.HTTPError(request.full_url, 404, "missing", {}, io.BytesIO(b'{"error":"missing"}'))
        assert path == "/GB"
        return io.BytesIO((json.dumps({"name":"Test & demo.gb", "directory":False, "size":len(fixture)})+"\n").encode())
    if route == "/api/file":
        assert path == "/GB/Test & demo.gb"
        return io.BytesIO(fixture)
    if route == "/api/checksum":
        assert path == "/GB/Test & demo.gb"
        crc = zlib.crc32(fixture) ^ mode["bad_crc"]
        return io.BytesIO(json.dumps({"crc32":"%08x" % crc, "bytes":len(fixture)}).encode())
    raise AssertionError("Unexpected route: "+route)
old = urllib.request.urlopen
urllib.request.urlopen = fake_open
try:
    client = ns["WifiTarget"]("192.0.2.1", "012345")
    assert client.list("GB") == [("Test & demo.gb", False, len(fixture))]
    assert client.read("GB/Test & demo.gb") == fixture
    mode["bad_crc"] = True
    try:
        client.read("GB/Test & demo.gb")
        raise AssertionError("bad CRC accepted")
    except IOError:
        failures.append("bad CRC refused")
    mode["missing"] = True
    try:
        client.require_physical_sd()
        raise AssertionError("missing media accepted")
    except ns["SaveStorageUnavailable"]:
        failures.append("no physical SD refused")
finally:
    urllib.request.urlopen = old
assert len(calls) == 7
assert calls[0][:2] == ("POST", "/api/session")
assert all(m == "GET" for m,r,p in calls[1:])
print(json.dumps({"tests": 4, "passed":4, "calls":calls, "expected_refusals":failures, "real_network_calls":0, "storage_mutations":0},indent=2))
