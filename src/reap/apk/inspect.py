"""Everything reap reads from an APK file, without Android SDK tools (docs/topics/install.md)."""

from __future__ import annotations

import hashlib
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

from reap.apk.axml import parse_manifest
from reap.apk.signing import signer_digests
from reap.errors import ApkError

# What zipfile raises on a missing or corrupt archive: a bad structure or offset, no manifest, a broken
# deflate stream, an unsupported zip feature, an encrypted entry. tests/test_apk_inspect.py corrupts APKs
# byte by byte to find them.
_UNREADABLE = (OSError, zipfile.BadZipFile, KeyError, zlib.error, NotImplementedError, RuntimeError)
# Android reads only these. Refusing the rest up front means zipfile never reaches bz2 or lzma.
_COMPRESSION = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)


@dataclass(frozen=True)
class ApkInfo:
    package: str
    version_code: int
    version_name: str
    min_sdk: int
    abis: tuple[str, ...]
    signers: tuple[str, ...]
    sha256: str


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_apk(path: Path) -> ApkInfo:
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as archive:
            entry = archive.getinfo("AndroidManifest.xml")
            if entry.compress_type not in _COMPRESSION:
                raise ApkError(f"{path.name}: AndroidManifest.xml has compression method {entry.compress_type}")
            manifest = parse_manifest(archive.read(entry))
            abis = sorted({
                name.split("/")[1]
                for name in archive.namelist()
                if name.startswith("lib/") and name.count("/") >= 2 and name.endswith(".so")
            })
    except _UNREADABLE as exc:
        raise ApkError(f"{path.name}: not a readable APK ({exc})") from exc
    return ApkInfo(
        package=manifest.package,
        version_code=manifest.version_code,
        version_name=manifest.version_name,
        min_sdk=manifest.min_sdk,
        abis=tuple(abis),
        signers=signer_digests(path),
        sha256=file_sha256(path),
    )
