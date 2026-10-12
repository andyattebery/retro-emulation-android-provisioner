"""Pack entries as reap reads them (docs/topics/pack.md#entry-format)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PackEntry:
    id: str
    name: str
    url: str
    source: str
    preferred_apk_index: int
    settings: dict[str, Any]
    allow_id_change: bool
    raw: dict[str, Any]

    @property
    def track_only(self) -> bool:
        return self.settings.get("trackOnly") is True


@dataclass(frozen=True)
class Pack:
    tag: str
    variant: str
    entries: tuple[PackEntry, ...]

    def by_id(self, entry_id: str) -> PackEntry | None:
        return next((e for e in self.entries if e.id == entry_id), None)


def parse_entry(raw: dict[str, Any]) -> PackEntry:
    settings = raw.get("additionalSettings") or "{}"
    if isinstance(settings, str):
        settings = json.loads(settings)
    index = raw.get("preferredApkIndex")
    return PackEntry(
        id=str(raw["id"]),
        name=str(raw.get("name", "")),
        url=str(raw["url"]),
        source=str(raw.get("overrideSource") or ""),
        preferred_apk_index=-1 if index is None else int(index),
        settings=dict(settings),
        allow_id_change=bool(raw.get("allowIdChange")),
        raw=raw,
    )


def parse_pack(data: dict[str, Any], tag: str, variant: str) -> Pack:
    return Pack(tag, variant, tuple(parse_entry(raw) for raw in data.get("apps", [])))


def entry_from_source(key: str, source: dict[str, Any]) -> PackEntry:
    """A built-in inline source (Obtainium itself) in the shape of a pack entry."""
    return PackEntry(
        id=key,
        name=key,
        url=str(source["url"]),
        source=str(source.get("overrideSource") or ""),
        preferred_apk_index=-1,
        settings=dict(source.get("additionalSettings") or {}),
        allow_id_change=False,
        raw={},
    )
