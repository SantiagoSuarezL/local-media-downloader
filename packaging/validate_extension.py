"""Validate a packaged browser-extension ZIP/XPI before release.

The release workflow used to zip ``apps/extension/dist`` with PowerShell's
``Compress-Archive`` on Windows, which writes entries with backslash
separators (``src\\popup\\index.html``). Browsers expect the ZIP-spec forward
slash, so Firefox reported the popup/icons missing while ``tar -tf`` hid the
problem by normalizing the names. This validator therefore reads entry
names from the raw central directory instead of ``zipfile``: on Windows,
``ZipInfo`` rewrites OS separators to ``/`` on read, which would mask
exactly the bug it exists to catch.

Stdlib only, no project imports: it runs in CI before any package is
importable, and its regression tests load it by path.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

_EOCD = b"PK\x05\x06"
_CENTRAL = b"PK\x01\x02"
_DRIVE = re.compile(r"^[A-Za-z]:")

# Central-directory header field offsets (fixed part is 46 bytes).
_CDIR_SIG = 0
_CDIR_NAME_LEN = 28
_CDIR_EXTRA_LEN = 30
_CDIR_COMMENT_LEN = 32
_CDIR_FIXED = 46
_EOCD_TOTAL = 10
_EOCD_CD_OFFSET = 16
_EOCD_SIZE = 22


def raw_entry_names(data: bytes) -> list[str]:
    """Entry names exactly as stored in the ZIP central directory."""
    eocd = data.rfind(_EOCD)
    if eocd < 0 or len(data) - eocd < _EOCD_SIZE:
        raise ValueError("not a ZIP file (end-of-central-directory record missing)")
    (total,) = struct.unpack_from("<H", data, eocd + _EOCD_TOTAL)
    (offset,) = struct.unpack_from("<I", data, eocd + _EOCD_CD_OFFSET)
    if total == 0xFFFF or offset == 0xFFFFFFFF:
        raise ValueError("ZIP64 archives are not supported by this validator")
    names: list[str] = []
    pos = offset
    for _ in range(total):
        if data[pos : pos + 4] != _CENTRAL:
            raise ValueError(f"corrupt central directory at byte {pos}")
        name_len, extra_len, comment_len = struct.unpack_from("<HHH", data, pos + _CDIR_NAME_LEN)
        start = pos + _CDIR_FIXED
        names.append(data[start : start + name_len].decode("utf-8"))
        pos = start + name_len + extra_len + comment_len
    return names


def _manifest_paths(manifest: dict) -> list[str]:
    paths: list[str] = []
    background = manifest.get("background") or {}
    if background.get("service_worker"):
        paths.append(background["service_worker"])
    paths.extend(background.get("scripts") or [])
    action = manifest.get("action") or {}
    if action.get("default_popup"):
        paths.append(action["default_popup"])
    for group in (manifest.get("icons") or {}, action.get("default_icon") or {}):
        paths.extend(group.values())
    return paths


def validate_entries(
    entries: list[str], manifest: dict | None, expected_version: str | None
) -> list[str]:
    """Pure checks over the raw entry list; returns human-readable errors."""
    errors: list[str] = []
    if len(entries) != len(set(entries)):
        errors.append("duplicate entries in archive")
    for entry in entries:
        if "\\" in entry:
            errors.append(f"entry uses backslash separators: {entry!r}")
        if entry.startswith("/") or _DRIVE.match(entry):
            errors.append(f"entry is an absolute path: {entry!r}")
        if ".." in entry.split("/"):
            errors.append(f"entry escapes the archive root: {entry!r}")
        lowered = entry.lower()
        if lowered == ".env" or lowered.endswith("/.env"):
            errors.append(f"secret file must never ship: {entry!r}")
        if "node_modules" in entry.split("/"):
            errors.append(f"development artifact must never ship: {entry!r}")
    if "manifest.json" not in entries:
        errors.append("manifest.json must exist at the archive root")
        return errors
    if manifest is None:
        return errors
    for path in _manifest_paths(manifest):
        if path not in entries:
            errors.append(f"manifest references a missing file: {path}")
    if expected_version is not None and manifest.get("version") != expected_version:
        errors.append(
            f"manifest version {manifest.get('version')!r} != expected {expected_version!r}"
        )
    return errors


def validate_zip(path: Path, expected_version: str | None) -> list[str]:
    data = path.read_bytes()
    try:
        entries = raw_entry_names(data)
    except ValueError as exc:
        return [str(exc)]
    manifest: dict | None = None
    if "manifest.json" in entries:
        try:
            with zipfile.ZipFile(path) as archive:
                manifest = json.loads(archive.read("manifest.json"))
        except (zipfile.BadZipFile, KeyError, json.JSONDecodeError) as exc:
            return [f"unreadable manifest.json: {exc}"]
    return validate_entries(entries, manifest, expected_version)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    parser.add_argument("--version", help="expected manifest version")
    args = parser.parse_args(argv)
    failed = False
    for archive in args.archives:
        errors = validate_zip(archive, args.version)
        if errors:
            failed = True
            print(f"INVALID {archive}:", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
        else:
            print(f"OK {archive}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
