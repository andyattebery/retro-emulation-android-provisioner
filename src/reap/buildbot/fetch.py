"""Download, extract and CRC-check one core (docs/topics/retroarch.md#index-and-crc)."""

from __future__ import annotations

import contextlib
import os
import re
import zipfile
import zlib
from pathlib import Path

from reap.buildbot.index import core_url
from reap.errors import CoreError, NetError
from reap.net import Http


def _drop_other_versions(cache_dir: Path, build_id: str, keep: Path) -> None:
    """The cache keeps only the latest version of each build (docs/topics/install.md#state-and-cache): reap never
    installs an older one from it. Whole names only, so another build's files (`foo-bar-<crc>.so`,
    `foo2010-<crc>.so`) stay. Best effort: an error here never fails the core."""
    version = re.compile(re.escape(build_id) + r"-[0-9a-f]{8}\.so")
    with contextlib.suppress(OSError):  # the folder can't be listed
        for path in cache_dir.iterdir():
            if path.name != keep.name and version.fullmatch(path.name):
                with contextlib.suppress(OSError):  # one that can't be deleted doesn't stop the others
                    path.unlink()


def fetch_core(http: Http, cache_dir: Path, abi: str, build_id: str, crc: str) -> Path:
    """Every failure is a ReapError and leaves no file behind, so the step can report it as this core's."""
    cache_dir = Path(cache_dir)
    dest = cache_dir / f"{build_id}-{crc}.so"
    url = core_url(abi, build_id)
    archive = cache_dir / f"{build_id}.zip.part"
    tmp = dest.with_suffix(".so.tmp")
    try:
        if dest.exists():  # can raise when the cache folder can't be read, so it sits inside the try
            _drop_other_versions(cache_dir, build_id, dest)
            return dest
        response = http.download(url, archive)
        # As ApkCache.fetch: urllib reports a body cut short as a 200, so check it against Content-Length.
        expected, size = response.headers.get("content-length", ""), archive.stat().st_size
        if expected.isdigit() and size != int(expected):
            raise NetError(f"{url}: download stopped after {size} of {expected} bytes")
        # Only zipfile runs in this try. What it raises on a bad archive is an open set (see inspect_apk):
        # NotImplementedError for an unknown compression method, RuntimeError for an encrypted entry, ...
        try:
            with zipfile.ZipFile(archive) as bundle:
                names = [n for n in bundle.namelist() if n.endswith(".so")]
                payload = bundle.read(names[0]) if len(names) == 1 else None
        except Exception as exc:
            raise CoreError(f"{build_id}: the download could not be unpacked ({exc})") from exc
        if len(names) != 1:
            raise CoreError(f"{build_id}: expected one .so in the zip, found {len(names)}")
        actual = f"{zlib.crc32(payload) & 0xFFFFFFFF:08x}"
        if actual != crc:
            raise CoreError(f"{build_id}: CRC {actual} does not match the index's {crc}")
        tmp.write_bytes(payload)
        os.replace(tmp, dest)
    except OSError as exc:  # the cache folder can't be read or written: this core fails, not the run
        raise CoreError(f"{build_id}: {exc}") from exc
    finally:
        for leftover in (archive, tmp):  # whatever is left is partial or not wanted
            with contextlib.suppress(OSError):  # a broken cache folder fails this too; the real error must win
                leftover.unlink(missing_ok=True)
    _drop_other_versions(cache_dir, build_id, dest)
    return dest
