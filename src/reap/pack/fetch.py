"""Fetches a pack release asset and caches it by tag (docs/topics/pack.md#releases)."""

from __future__ import annotations

import json
from pathlib import Path

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.model import Pack, parse_pack

PACK_API = "https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack"


def asset_name(tag: str, variant: str) -> str:
    middle = "" if variant == "standard" else "dual-screen-"
    return f"obtainium-emulation-pack-{middle}{tag}.json"


def _load(path: Path, tag: str, variant: str) -> Pack:
    return parse_pack(json.loads(path.read_text(encoding="utf-8")), tag, variant)


def fetch_pack(http: Http, cache_dir: Path, version: str, variant: str) -> Pack:
    if version != "latest":
        cached = cache_dir / version / f"{variant}.json"
        if cached.exists():
            return _load(cached, version, variant)
    url = f"{PACK_API}/releases/latest" if version == "latest" else f"{PACK_API}/releases/tags/{version}"
    release = http.get_json(url)
    tag = release["tag_name"]
    cached = cache_dir / tag / f"{variant}.json"
    if not cached.exists():
        name = asset_name(tag, variant)
        asset = next((a for a in release.get("assets", []) if a.get("name") == name), None)
        if asset is None:
            raise ResolveError(f"pack release {tag} has no {name}")
        body = http.get(asset["browser_download_url"]).body
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(body)
    return _load(cached, tag, variant)
