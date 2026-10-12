"""Fetches a pack release asset and caches it by tag (docs/topics/pack.md#releases)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.model import Pack, parse_pack

PACK_API = "https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack"


def asset_name(tag: str, variant: str) -> str:
    middle = "" if variant == "standard" else "dual-screen-"
    return f"obtainium-emulation-pack-{middle}{tag}.json"


def _check_tag(tag: str) -> str:
    """A tag becomes a directory name in the cache, so it must be one plain path component."""
    if not tag or tag in (".", "..") or "/" in tag or "\\" in tag:
        raise ResolveError(f"unsafe pack tag {tag!r}")
    return tag


def _decode(body: bytes, tag: str, variant: str, source: str) -> Pack:
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise ResolveError(f"pack file {source} for {tag} is not JSON") from exc
    return parse_pack(data, tag, variant)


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
        if cached.exists():
            return _decode(cached.read_bytes(), version, variant, str(cached))
    url = f"{PACK_API}/releases/latest" if version == "latest" else f"{PACK_API}/releases/tags/{version}"
    release = http.get_json(url)
    tag = _check_tag(release["tag_name"])
    cached = cache_dir / tag / f"{variant}.json"
    if cached.exists():
        return _decode(cached.read_bytes(), tag, variant, str(cached))
    name = asset_name(tag, variant)
    asset = next((a for a in release.get("assets", []) if a.get("name") == name), None)
    if asset is None:
        raise ResolveError(f"pack release {tag} has no {name}")
    body = http.get(asset["browser_download_url"]).body
    pack = _decode(body, tag, variant, name)  # validate before anything reaches the cache
    _write_atomic(cached, body)
    return pack
