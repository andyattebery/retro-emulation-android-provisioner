"""Fetches a pack release asset and caches it by tag (docs/topics/pack.md#releases)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from reap.errors import CacheError, ResolveError
from reap.net import Http
from reap.pack.model import BAD_DATA, Pack, parse_pack

PACK_API = "https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack"


def asset_name(tag: str, variant: str) -> str:
    middle = "" if variant == "standard" else "dual-screen-"
    return f"obtainium-emulation-pack-{middle}{tag}.json"


def _check_tag(tag) -> str:
    """A tag becomes a directory name in the cache, so it must be one plain path component."""
    if not isinstance(tag, str) or not tag or tag in (".", "..") or "/" in tag or "\\" in tag:
        raise ResolveError(f"unsafe pack tag {tag!r}")
    return tag


def _unreadable(url: str, exc: Exception) -> ResolveError:
    return ResolveError(f"{url}: not a release reap can read ({type(exc).__name__}: {exc})")


def _decode(body: bytes, tag: str, variant: str, source: str) -> Pack:
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise ResolveError(f"pack file {source} for {tag} is not JSON") from exc
    if not isinstance(data, dict) or not isinstance(data.get("apps"), list):
        raise ResolveError(f"pack file {source} for {tag} has no list of apps")
    return parse_pack(data, tag, variant)


def _cache_error(exc: OSError) -> CacheError:
    """The cache folder can't be read or written. Every app needs the pack, so planning stops this device, not the run."""
    return CacheError(f"the pack cache can't be read or written ({exc})")


def _read_cached(path: Path) -> bytes | None:
    """The cached pack file; None when it isn't cached."""
    try:
        return path.read_bytes() if path.exists() else None  # exists() can raise when the cache folder can't be read
    except OSError as exc:
        raise _cache_error(exc) from exc


def _write_atomic(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    try:
        part.write_bytes(body)
        os.replace(part, path)
    except BaseException:
        part.unlink(missing_ok=True)
        raise


def fetch_pack(http: Http, cache_dir: Path, version: str, variant: str) -> Pack:
    if version != "latest":
        _check_tag(version)
        cached = cache_dir / version / f"{variant}.json"
        body = _read_cached(cached)
        if body is not None:
            return _decode(body, version, variant, str(cached))
    url = f"{PACK_API}/releases/latest" if version == "latest" else f"{PACK_API}/releases/tags/{version}"
    release = http.get_json(url)
    try:
        tag = release["tag_name"]
    except BAD_DATA as exc:
        raise _unreadable(url, exc) from exc
    tag = _check_tag(tag)
    cached = cache_dir / tag / f"{variant}.json"
    body = _read_cached(cached)
    if body is not None:
        return _decode(body, tag, variant, str(cached))
    name = asset_name(tag, variant)
    try:
        asset = next((a for a in release.get("assets", []) if a.get("name") == name), None)
        download = None if asset is None else asset["browser_download_url"]
    except BAD_DATA as exc:
        raise _unreadable(url, exc) from exc
    if download is None:
        raise ResolveError(f"pack release {tag} has no {name}")
    body = http.get(download).body
    pack = _decode(body, tag, variant, name)  # validate before anything reaches the cache
    try:
        _write_atomic(cached, body)
    except OSError as exc:
        raise _cache_error(exc) from exc
    return pack
