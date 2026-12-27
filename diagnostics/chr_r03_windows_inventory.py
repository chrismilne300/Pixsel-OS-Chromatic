#!/usr/bin/env python3
"""Windows USB inventory only. No port open, reset, flash or device commands.

Default: synthetic self-tests. Explicit --enumerate uses the read-only Windows
PnP enumeration API through PowerShell, with normalized/redacted output only.
"""
import argparse
import json
import re
import subprocess
import sys
import unittest

# Exclude device instance suffixes and all unrelated devices in PowerShell.
# Do not query serial number, parent path, or device content.
PS = r"""
$ErrorActionPreference = 'Stop'
$rows = @(
  Get-PnpDevice -PresentOnly | ForEach-Object {
    $id = $_.InstanceId
    $port = $null
    $role = $null
    $mi = $null
    if ($id -match '^USB\\VID_374E&PID_(01[0-9A-F]{2})&MI_(00|02)\\') {
      $vid = '374E'
      $pid = $Matches[1].ToUpperInvariant()
      $mi = $Matches[2]
      if ($mi -eq '00') {
        $role = 'uvc'
      } else {
        $role = 'cdc'
        if ($_.FriendlyName -match '\((COM[1-9][0-9]*)\)$') {
          $port = $Matches[1].ToUpperInvariant()
        }
      }
    } elseif ($id -match '^USB\\VID_33AA&PID_0120\\') {
      $vid = '33AA'
      $pid = '0120'
      $role = 'gwu2x'
    }
    if ($role) {
      $status = if ($_.Status -eq 'OK') {'OK'} else {'OTHER'}
      [pscustomobject]@{role=$role;vid=$vid;pid=$pid;mi=$mi;port=$port;status=$status}
    }
  }
)
ConvertTo-Json -InputObject $rows -Compress
"""
KEYS = {"role", "vid", "pid", "mi", "port", "status"}


def validate(raw):
    if type(raw) is not str or len(raw) > 65536:
        raise ValueError("invalid inventory text size")
    data = json.loads(raw)
    if type(data) is not list or len(data) > 64:
        raise ValueError("expected normalized array")
    seen = set()
    result = []
    for row in data:
        if type(row) is not dict or set(row) != KEYS:
            raise ValueError("unexpected inventory fields")
        role, vid, pid, mi, port, status = (row[k] for k in
            ("role", "vid", "pid", "mi", "port", "status"))
        if status not in ("OK", "OTHER"):
            raise ValueError("unexpected status")
        if role in ("uvc", "cdc"):
            if (vid != "374E" or type(pid) is not str or
                    not re.fullmatch(r"01[0-9A-F]{2}", pid) or
                    mi != ("00" if role == "uvc" else "02")):
                raise ValueError("unexpected Chromatic identity")
        elif role == "gwu2x":
            if (vid, pid, mi) != ("33AA", "0120", None):
                raise ValueError("unexpected GWU2X identity")
        else:
            raise ValueError("unexpected role")
        if port is not None and (role != "cdc" or type(port) is not str or
                                 not re.fullmatch(r"COM[1-9][0-9]{0,7}", port)):
            raise ValueError("unexpected port")
        key = (role, vid, pid, mi, port)
        if key in seen:
            raise ValueError("ambiguous duplicate endpoint")
        seen.add(key)
        result.append(row)
    return result


def enumerate_windows():
    if sys.platform != "win32":
        raise RuntimeError("Windows only; no enumeration performed")
    # Windows-only query with fixed arguments; no shell interpolation.
    # Never use serial, WinUSB, raw device, or programming APIs here.
    result = subprocess.run(["powershell.exe", "-NoLogo", "-NoProfile",
        "-NonInteractive", "-Command", PS],
        capture_output=True, text=True, encoding="utf-8", errors="strict", timeout=20)
    if result.returncode != 0:
        raise RuntimeError("PnP enumeration failed; no device action attempted")
    return validate(result.stdout)


def fixture(role="cdc", vid="374E", pid="0101", mi="02", port="COM5", status="OK"):
    return dict(role=role, vid=vid, pid=pid, mi=mi, port=port, status=status)


class Test(unittest.TestCase):
    def test_observed(self):
        rows = [fixture(), fixture(role="uvc", mi="00", port=None),
                fixture(role="gwu2x", vid="33AA", pid="0120", mi=None, port=None)]
        self.assertEqual(validate(json.dumps(rows)), rows)

    def test_player_number_not_fixed(self):
        self.assertEqual(validate(json.dumps([fixture(pid="01FF", port="COM9")]))[0]["port"], "COM9")

    def test_unplugged(self):
        self.assertEqual(validate("[]"), [])

    def test_invalid(self):
        for row in (fixture(vid="1234"), fixture(mi="00"), fixture(pid="0201"),
                    fixture(role="other"), fixture(port="COM5:reset"),
                    fixture(status="private data"), dict(fixture(), serial="sensitive"),
                    fixture(role="uvc", mi="00")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                validate(json.dumps([row]))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate(json.dumps([fixture(), fixture()]))

    def test_missing_port_not_fabricated(self):
        self.assertIsNone(validate(json.dumps([fixture(port=None)]))[0]["port"])

    def test_wrong_platform(self):
        if sys.platform != "win32":
            with self.assertRaises(RuntimeError):
                enumerate_windows()

    def test_bad_shape(self):
        for raw in ("{}", "null", "invalid", "[" + " " * 65536 + "]"):
            with self.assertRaises((ValueError, json.JSONDecodeError)):
                validate(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enumerate", action="store_true",
                        help="explicitly run read-only Windows PnP listing")
    args = parser.parse_args()
    if args.enumerate:
        try:
            print(json.dumps(enumerate_windows(), indent=2))
        except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as e:
            parser.exit(1, "Inventory unavailable: " + str(e) + "\n")
    else:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
