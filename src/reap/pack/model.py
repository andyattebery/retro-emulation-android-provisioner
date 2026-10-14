"""Pack entries as reap reads them (docs/topics/pack.md#entry-format)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

# What data of the wrong shape raises when reap reads it: a missing key or item, a value of the wrong type, text
# that isn't JSON or a number. The pack, GitHub and web pages are third-party and change without reap changing.
BAD_DATA = (LookupError, TypeError, ValueError, AttributeError)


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
    problem: str = ""  # set when the pack file has this entry malformed; reap refuses the entry with it

    @property
    def track_only(self) -> bool:
        return self.settings.get("trackOnly") is True


@dataclass(frozen=True)
class Pack:
    tag: str
    variant: str
    entries: tuple[PackEntry, ...]
    skipped: tuple[str, ...] = ()  # one line for each entry without an id, which no app can name
    # The `apps` list exactly as published, every item, for the Obtainium import (docs/topics/obtainium.md#what-reap-sends).
    published: tuple[Any, ...] = field(default=(), compare=False, repr=False)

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
    """Every entry, read leniently: a malformed entry fails only an app that needs it, never the whole pack."""
    entries, skipped = [], []
    for number, raw in enumerate(data.get("apps", []), start=1):
        try:
            entries.append(parse_entry(raw))
            continue
        except BAD_DATA as exc:
            problem = f"the pack's entry is malformed ({type(exc).__name__}: {exc})"
        if isinstance(raw, dict) and raw.get("id") is not None:
            entries.append(PackEntry(
                str(raw["id"]), str(raw.get("name", "")), str(raw.get("url", "")),
                str(raw.get("overrideSource") or ""), -1, {}, False, raw, problem,
            ))
        else:
            name = f" ({raw['name']})" if isinstance(raw, dict) and raw.get("name") else ""
            skipped.append(f"the pack's entry {number}{name} has no id, so reap skips it")
    return Pack(tag, variant, tuple(entries), tuple(skipped), tuple(data.get("apps", [])))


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
