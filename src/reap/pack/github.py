"""Port of Obtainium's GitHub source (lib/app_sources/github.dart), 'date' sorting only."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.choose import Candidate, filter_apks, is_apk_type
from reap.pack.model import PackEntry

_YEAR_ZERO = datetime(1, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Found:
    version: str
    candidates: list[Candidate]


def _tag(release: dict[str, Any]) -> Any:
    tag = release.get("tag_name")
    return tag if tag is not None else release.get("name")


def _published(release: dict[str, Any]) -> datetime:
    value = release.get("published_at")
    if not isinstance(value, str):
        return _YEAR_ZERO
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return _YEAR_ZERO


def _owner_repo(url: str) -> tuple[str, str]:
    parts = [p for p in urlparse(url).path.split("/") if p]
    if len(parts) < 2:
        raise ResolveError(f"{url} does not name a GitHub owner and repository")
    return parts[0], parts[1]


def _position_latest(releases: list[dict], latest: dict | None) -> None:
    if latest is None or _tag(latest) is None or not releases or _tag(latest) == _tag(releases[-1]):
        return
    for index, release in enumerate(releases):
        if _tag(release) == _tag(latest):
            releases.append(releases.pop(index))
            return


def _select(releases: list[dict], s: dict[str, Any]) -> tuple[dict, list[Candidate]] | None:
    include_pre = s.get("includePrereleases") is True
    fallback = s.get("fallbackToOlderReleases") is True
    title_re = re.compile(s["filterReleaseTitlesByRegEx"]) if s.get("filterReleaseTitlesByRegEx") else None
    notes_re = re.compile(s["filterReleaseNotesByRegEx"]) if s.get("filterReleaseNotesByRegEx") else None
    skipped = 0
    for index, release in enumerate(releases):
        if not fallback and index > skipped:
            break
        if not include_pre and release.get("prerelease") is True:
            skipped += 1
            continue
        if release.get("draft") is True:
            skipped += 1
            continue
        title = release.get("name") or ""
        if not title.strip():
            title = str(release.get("tag_name") or "")
        if title_re and not title_re.search(title.strip()):
            continue
        if notes_re and not notes_re.search((release.get("body") or "").strip()):
            continue
        assets = [
            Candidate(a["name"], a["browser_download_url"])
            for a in release.get("assets", [])
            if is_apk_type(a.get("name", ""))
        ]
        candidates = filter_apks(assets, s.get("apkFilterRegEx"), s.get("invertAPKFilter"))
        if not candidates and s.get("trackOnly") is not True:
            continue
        return release, candidates
    return None


def resolve_github(entry: PackEntry, http: Http) -> Found:
    owner, repo = _owner_repo(entry.url)
    base = f"https://api.github.com/repos/{owner}/{repo}/releases"
    settings = entry.settings
    latest = http.get_json(f"{base}/latest") if settings.get("verifyLatestTag") is True else None
    fetched = http.get_json(f"{base}?per_page=100")
    if not isinstance(fetched, list):
        raise ResolveError(f"{entry.name}: GitHub returned no release list for {owner}/{repo}")
    releases = list(fetched)
    if latest is not None and not any(_tag(r) == _tag(latest) for r in releases):
        releases = [latest, *releases]
    releases.sort(key=_published)
    _position_latest(releases, latest)
    releases.reverse()
    chosen = _select(releases, settings)
    if chosen is None:
        raise ResolveError(f"{entry.name}: no release with a matching APK in {owner}/{repo}")
    release, candidates = chosen
    version = str(_tag(release) or "")
    if not version:
        raise ResolveError(f"{entry.name}: release in {owner}/{repo} has no version tag")
    return Found(version=version, candidates=candidates)
