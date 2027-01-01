#!/usr/bin/env python3
"""PS-TEST-01: local build-only R97 report ZIP. Never contacts hardware or uploads."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import uuid
import zipfile

PREFIX = "CHR-R97-fpga-"
LOG_NAMES = (
    "git-init.log", "git-line-endings.log", "git-fetch.log", "git-checkout.log",
    "git-head.log", "git-tree.log", "git-mister.log", "git-clean.log", "gowin.log",
    "gowin-stdout.log", "gowin-stderr.log", "gowin-options.log", "gowin-preflight.log", "gowin-help.log",
)
REPORT_DIRS = ("source/fpga/esp32t/impl/pnr", "source/fpga/esp32t/impl/gwsynthesis")
REPORT_EXTENSIONS = frozenset((".log", ".txt", ".html", ".htm", ".rpt", ".tr", ".twr", ".json", ".csv", ".xml", ".pin"))


def checked_stat(path: Path, kind: str | None = None):
    result = path.lstat()
    # Windows junctions and other reparse points need an explicit check, not just is_symlink().
    if stat.S_ISLNK(result.st_mode) or getattr(result, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
        raise ValueError(f"Unexpected reparse point/symlink: {path.name}")
    if kind == "file" and not stat.S_ISREG(result.st_mode):
        raise ValueError(f"Not a regular file: {path.name}")
    if kind == "dir" and not stat.S_ISDIR(result.st_mode):
        raise ValueError(f"Not a regular directory: {path.name}")
    return result


def checked_relative(root: Path, relative: str, kind: str):
    # The only callers use internal allowlisted paths. Walk components to reject directory links.
    parts = relative.split("/")
    if any(not p or p in (".", "..") or "\\" in p or ":" in p for p in parts):
        raise ValueError("Unsafe evidence relative path")
    p = root
    for i, component in enumerate(parts):
        p /= component
        try:
            checked_stat(p, kind if i == len(parts) - 1 else "dir")
        except FileNotFoundError:
            return None
    return p


def newest_session(builds: Path) -> Path:
    # If the newest potential session is inaccessible, fail instead of silently returning old evidence.
    candidates = []
    for child in builds.iterdir():
        if child.name.startswith(PREFIX):
            candidates.append((child.lstat().st_mtime_ns, child.name, child))
    if not candidates:
        raise FileNotFoundError("No CHR-R97-fpga-* session folder found.")
    return max(candidates)[2]


def select_evidence(session: Path):
    root = session.absolute()
    if not root.name.startswith(PREFIX):
        raise ValueError("Select a CHR-R97-fpga-* build session, not its source folder.")
    checked_stat(root, "dir")
    files = []
    missing = []
    batch = checked_relative(root, "R97-batch-report.json", "file")
    if batch is None:
        raise FileNotFoundError("R97 batch report missing.")
    files.append(batch)
    info = json.loads(batch.read_text(encoding="utf8"))
    expected = ("baseline", "crc", "tmem", "line") if info.get("mode") == "synth" else ("control",) if info.get("mode") == "control" else ()
    if info.get("checkpoint") != "CHR-R97" or not expected:
        raise ValueError("Not an R97 batch report")
    if info.get("status") == "STARTED":
        raise RuntimeError("Build is still running or was interrupted. Do not collect live reports.")
    for case in expected:
        folder = checked_relative(root, case, "dir")
        if folder is None:
            missing.append(case + "/")
            continue
        for name in ("R97-build-report.json",):
            path = checked_relative(root, case + "/" + name, "file")
            if path is not None:
                files.append(path)
            else:
                missing.append(case + "/" + name)
        for name in LOG_NAMES:
            relative = case + "/logs/" + name
            path = checked_relative(root, relative, "file")
            if path is not None:
                files.append(path)
            elif name == "gowin.log":
                missing.append(relative)
        for subdir in REPORT_DIRS:
            relative = case + "/" + subdir
            if case != "control" and subdir.endswith("/pnr"):
                continue
            folder = checked_relative(root, relative, "dir")
            if folder is None:
                missing.append(relative + "/")
                continue
            matched = []
            for path in sorted(folder.iterdir(), key=lambda p: p.name):
                if path.name.lower().startswith(("evt1_x2.", "evt1_x2_")) and path.suffix.lower() in REPORT_EXTENSIONS:
                    checked_stat(path, "file")
                    matched.append(path)
            if not matched:
                missing.append(relative + "/[reports]")
            files.extend(matched)
    return root, files, missing


def collect(session: Path, desktop: Path) -> tuple[Path, int, list[str]]:
    root, paths, missing = select_evidence(session)
    if not paths:
        raise FileNotFoundError("No R97 evidence files found.")
    # Desktop is the user-selected OS special folder. No arbitrary folder scanning.
    if not desktop.is_dir():
        raise FileNotFoundError("Desktop folder unavailable.")
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:19]
    destination = desktop / f"Pixsel_Chromatic_R97_Evidence_{stamp}_{uuid.uuid4().hex[:8]}.zip"
    partial = destination.with_suffix(".zip.partial")
    index = []
    did_create = False
    try:
        archive = zipfile.ZipFile(partial, mode="x", compression=zipfile.ZIP_DEFLATED, strict_timestamps=False)
        did_create = True
        with archive:
            for path in paths:
                relative = path.relative_to(root).as_posix()
                if checked_relative(root, relative, "file") is None:
                    raise FileNotFoundError(f"Evidence disappeared: {relative}")
                checksum = hashlib.sha256()
                count = 0
                # Entry checksum covers exactly the bytes included, rather than a second read of live logs.
                with path.open("rb") as src, archive.open(relative, "w", force_zip64=True) as dst:
                    initial = os.fstat(src.fileno())
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        dst.write(chunk)
                        checksum.update(chunk)
                        count += len(chunk)
                    final = os.fstat(src.fileno())
                    if initial.st_size != final.st_size or initial.st_mtime_ns != final.st_mtime_ns or count != final.st_size:
                        raise RuntimeError(f"Evidence is changing: {relative}. Wait for the build to finish.")
                index.append({"path": relative, "bytes": count, "sha256": checksum.hexdigest()})
            archive.writestr("R97-evidence-index.json", json.dumps({
                "rule": "PS-TEST-01", "checkpoint": "CHR-R97", "session": root.name,
                "collected_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "missing_expected": missing, "original_files": index, "firmware_included": False,
            }, indent=2) + "\n")
        # New unique filename; never replace an existing ZIP.
        if destination.exists():
            raise FileExistsError("Unexpected destination ZIP collision")
        partial.rename(destination)
        did_create = False
    finally:
        if did_create:
            partial.unlink()  # Only the incomplete ZIP created by this run; no original evidence changes.
    return destination, len(paths), missing


def windows_desktop() -> Path:
    if os.name != "nt":
        raise RuntimeError("Windows Desktop collector; use tests for non-Windows fixtures.")
    import ctypes
    buf = ctypes.create_unicode_buffer(32768)
    # CSIDL_DESKTOPDIRECTORY: shell-resolved Desktop, including profile redirection.
    result = ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)
    if result != 0 or not buf.value:
        raise RuntimeError("Windows Desktop location unavailable.")
    return Path(buf.value)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-path", type=Path, help="Optional exact CHR-R97-fpga-* folder; default newest local build")
    parser.add_argument("--no-explorer", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.session_path is None:
            if not os.environ.get("LOCALAPPDATA"):
                raise RuntimeError("LOCALAPPDATA is not defined.")
            session = newest_session(Path(os.environ["LOCALAPPDATA"]) / "PixselStudios" / "ChromaticBuilds")
        else:
            session = args.session_path
        print("Session:", session.absolute(), flush=True)
        destination, count, missing = collect(session, windows_desktop())
        for name in missing:
            print("WARNING - Missing evidence (possibly early build failure):", name)
        print(f"\nSUCCESS - Evidence ZIP created ({count} original files plus index)\n{destination}")
        print("Review the local evidence and upload this single ZIP manually. No firmware is included.")
        if not args.no_explorer:
            try:
                subprocess.Popen(["explorer.exe", f"/select,{destination}"])
            except OSError:
                print("Could not open File Explorer; the ZIP is on your Desktop.")
        return 0
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        print("\nSTOP -", exc, file=sys.stderr)
        print("If access was denied, retry as administrator using the SAME Windows account as the build.\n"
              "Do not take ownership, change permissions, reconnect hardware or rebuild solely to collect evidence.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
