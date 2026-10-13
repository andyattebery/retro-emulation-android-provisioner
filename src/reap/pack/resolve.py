"""One pack entry -> one APK URL, the way Obtainium would choose it (docs/topics/pack.md)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.choose import BUNDLE_TYPES, filter_apks, filter_by_arch, pick
from reap.pack.github import resolve_github
from reap.pack.html import resolve_html
from reap.pack.model import BAD_DATA, PackEntry
from reap.pack.settings import refusal_reasons


@dataclass(frozen=True)
class Resolution:
    entry: PackEntry
    url: str
    file_name: str
    version: str


class Resolver:
    def __init__(self, http: Http):
        self._http = http
        self._memo: dict[tuple, Resolution] = {}

    def resolve(self, entry: PackEntry, abis: tuple[str, ...]) -> Resolution:
        abis = tuple(abis)
        key = (entry.id, entry.url, entry.preferred_apk_index, json.dumps(entry.settings, sort_keys=True), abis)
        if key not in self._memo:
            self._memo[key] = self._resolve(entry, abis)
        return self._memo[key]

    def _resolve(self, entry: PackEntry, abis: tuple[str, ...]) -> Resolution:
        try:
            return self._resolve_entry(entry, abis)
        except (re.error, *BAD_DATA) as exc:  # the entry or its source isn't the shape reap expects: only this app fails
            raise ResolveError(
                f"{entry.name}: unexpected data in the pack entry or from its source ({type(exc).__name__}: {exc})"
            ) from exc

    def _resolve_entry(self, entry: PackEntry, abis: tuple[str, ...]) -> Resolution:
        reasons = refusal_reasons(entry)
        if reasons:
            raise ResolveError(f"{entry.name}: refused: " + "; ".join(reasons))
        if entry.track_only:
            raise ResolveError(f"{entry.name}: track-only entries are never installed")
        if entry.source == "GitHub":
            found = resolve_github(entry, self._http)
        else:
            found = resolve_html(entry, self._http, abis)
        candidates = filter_apks(found.candidates, entry.settings.get("apkFilterRegEx"), entry.settings.get("invertAPKFilter"))
        if entry.settings.get("autoApkFilterByArch") is True:
            candidates = filter_by_arch(candidates, abis)
        chosen = pick(candidates, entry.preferred_apk_index)
        if chosen is None:
            raise ResolveError(f"{entry.name}: no APK left after filtering")
        if chosen.name.lower().endswith(BUNDLE_TYPES):
            raise ResolveError(f"{entry.name}: the chosen file {chosen.name} is a split-APK bundle, which reap does not install yet")
        return Resolution(entry, chosen.url, chosen.name, found.version)
