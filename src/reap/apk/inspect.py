"""Everything reap reads from an APK file, without Android SDK tools (docs/topics/install.md)."""

from __future__ import annotations

import hashlib
import zipfile
from dataclasses import dataclass
from pathlib import Path

from reap.apk.axml import parse_manifest
from reap.apk.signing import signer_digests
from reap.errors import ApkError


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
    # Only zipfile runs in this try. What it raises on a corrupt archive is an open set that changes
    # between Python versions: BadZipFile, KeyError, OSError, zlib.error, UnicodeDecodeError, EOFError,
    # NotImplementedError, RuntimeError, lzma.LZMAError, ...
    try:
        with zipfile.ZipFile(path) as archive:
            data, names = archive.read("AndroidManifest.xml"), archive.namelist()
    except Exception as exc:
        raise ApkError(f"{path.name}: not a readable APK ({exc})") from exc
    manifest = parse_manifest(data)
    abis = sorted({
        name.split("/")[1] for name in names if name.startswith("lib/") and name.count("/") >= 2 and name.endswith(".so")
    })
    return ApkInfo(
        package=manifest.package,
        version_code=manifest.version_code,
        version_name=manifest.version_name,
        min_sdk=manifest.min_sdk,
        abis=tuple(abis),
        signers=signer_digests(path),
        sha256=file_sha256(path),
    )
