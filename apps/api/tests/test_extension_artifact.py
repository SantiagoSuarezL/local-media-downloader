"""Regression tests for the extension artifact validator.

Incident (v0.1.2, LibreWolf): the release ZIP was built with PowerShell
``Compress-Archive`` on Windows, writing entries like ``src\\popup\\index.html``.
Firefox could not find the popup/icons; ``tar -tf`` hid it by normalizing
separators. The validator reads the raw central directory precisely so this
stays detectable on Windows too, where ``zipfile`` rewrites ``\\`` to ``/``
when *reading* names.
"""

import binascii
import importlib.util
import json
import struct
import zipfile
from pathlib import Path
from types import ModuleType

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_validator() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "validate_extension", _REPO_ROOT / "packaging" / "validate_extension.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validator = _load_validator()

MANIFEST = {
    "version": "0.1.3",
    "background": {
        "scripts": ["src/background/index.js"],
        "service_worker": "src/background/index.js",
        "type": "module",
    },
    "action": {"default_popup": "src/popup/index.html"},
    "icons": {"16": "icons/icon-16.png"},
}

FILES = {
    "manifest.json": json.dumps(MANIFEST).encode(),
    "src/background/index.js": b"void 0;",
    "src/popup/index.html": b"<html></html>",
    "icons/icon-16.png": b"\x89PNG",
}


def _stored_zip(files: dict[str, bytes]) -> bytes:
    """Minimal stored-method ZIP with entry names kept byte-for-byte.

    ``zipfile`` cannot be trusted to write a backslash name on Windows (it
    normalizes separators both ways), so the bad archive is built by hand.
    """
    out = bytearray()
    central = bytearray()
    for name, data in files.items():
        raw = name.encode()
        crc = binascii.crc32(data)
        offset = len(out)
        out += struct.pack(
            "<4sHHHHHIIIHH",
            b"PK\x03\x04",
            20,
            0,
            0,
            0,
            0,
            crc,
            len(data),
            len(data),
            len(raw),
            0,
        )
        out += raw + data
        central += struct.pack(
            "<4sHHHHHHIIIHHHHHII",
            b"PK\x01\x02",
            20,
            20,
            0,
            0,
            0,
            0,
            crc,
            len(data),
            len(data),
            len(raw),
            0,
            0,
            0,
            0,
            0,
            offset,
        )
        central += raw
    cd_offset = len(out)
    out += central
    out += struct.pack(
        "<4sHHHHIIH",
        b"PK\x05\x06",
        0,
        0,
        len(files),
        len(files),
        len(central),
        cd_offset,
        0,
    )
    return bytes(out)


def _write_good_zip(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in FILES.items():
            archive.writestr(name, data)


def test_good_zip_validates(tmp_path: Path) -> None:
    archive = tmp_path / "extension.zip"
    _write_good_zip(archive)
    assert validator.validate_zip(archive, "0.1.3") == []


def test_backslash_entries_are_rejected_from_raw_names(tmp_path: Path) -> None:
    bad = {
        name.replace("/", "\\") if name != "manifest.json" else name: data
        for name, data in FILES.items()
    }
    archive = tmp_path / "bad.zip"
    archive.write_bytes(_stored_zip(bad))

    # The raw parser must preserve the separators zipfile would normalize away.
    names = validator.raw_entry_names(archive.read_bytes())
    assert "src\\popup\\index.html" in names

    errors = validator.validate_zip(archive, "0.1.3")
    assert any("backslash" in error for error in errors)


def test_missing_manifest_references_are_reported(tmp_path: Path) -> None:
    archive = tmp_path / "extension.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("manifest.json", json.dumps(MANIFEST))
    errors = validator.validate_zip(archive, "0.1.3")
    assert any("missing file" in error for error in errors)


@pytest.mark.parametrize(
    "entries",
    [
        ["/etc/passwd"],
        ["../escape.txt"],
        ["dup.txt", "dup.txt"],
        [".env"],
        ["node_modules/pkg/index.js"],
    ],
)
def test_dangerous_entries_are_rejected(entries: list[str]) -> None:
    errors = validator.validate_entries(["manifest.json", *entries], MANIFEST, "0.1.3")
    assert errors


def test_version_mismatch_is_rejected(tmp_path: Path) -> None:
    archive = tmp_path / "extension.zip"
    _write_good_zip(archive)
    errors = validator.validate_zip(archive, "0.1.2")
    assert any("version" in error for error in errors)
