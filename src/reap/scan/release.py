"""Release rules: which release of an app's source is the newest (docs/topics/scanning.md#release-rules)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from reap.config.builtin import load_builtin
from reap.errors import ReapError, ScanError
from reap.net import Http
from reap.pack.fetch import fetch_pack
from reap.pack.github import resolve_github
from reap.pack.model import PackEntry, entry_from_source
from reap.scan.gitcache import GitCache


@dataclass(frozen=True)
class Release:
    name: str
    ref: str
    commit: str


def highest_tag(cache: GitCache, url: str, pattern: str) -> Release:
    """The tag whose numbers, read from `pattern`'s groups, are highest. v1.10.0 beats v1.9.0, and a group the
    tag leaves out (PPSSPP's two-part v1.20) counts as 0, so v1.20.4 beats v1.20 and v1.21 beats both. A group that is
    a letter counts as its place in the alphabet, so Dolphin's 2609b beats 2609a, which beats 2609."""
    best = None
    for name, commit in cache.tags(url).items():
        match = re.fullmatch(pattern, name)
        if match:
            key = tuple(int(group) if group.isdigit() else ord(group) - ord("a") + 1 if group else 0 for group in match.groups(""))
            if best is None or key > best[0]:
                best = (key, name, commit)
    if best is None:
        raise ScanError(f"{url}: no tag matches {pattern}")
    _key, name, commit = best
    return Release(name, f"refs/tags/{name}", commit)


def tag_release(cache: GitCache, url: str, name: str) -> Release:
    """A tag named in advance, such as a mapping's reviewed release."""
    tags = cache.tags(url)
    if name not in tags:
        raise ScanError(f"{url}: no tag {name}")
    return Release(name, f"refs/tags/{name}", tags[name])


def pack_release(cache: GitCache, url: str, entry_id: str, http: Http, pack_dir: Path) -> Release:
    """The release the pack installs for `entry_id`, picked as Obtainium picks it (the pack's latest release, the
    entry's GitHub settings: prereleases skipped unless included, newest by date), at its tag's commit. For an app
    whose tag names can't tell a release from a prerelease. Needs the GitHub API, which `pack_dir` caches the pack
    from as `reap pack` does."""
    try:
        pack = fetch_pack(http, pack_dir, "latest")
    except ReapError as exc:
        raise ScanError(f"{entry_id}: the pack can't be read: {exc}") from exc
    entry = pack.by_id(entry_id)
    if entry is None:
        raise ScanError(f"{entry_id}: not in pack {pack.tag}")
    if entry.problem:
        raise ScanError(f"{entry_id}: {entry.problem}")
    if _repository(entry.url) != _repository(url):
        raise ScanError(f"{entry_id}: the pack's entry points at {entry.url}, not {url}")
    if entry.source != "GitHub":
        raise ScanError(f"{entry_id}: the pack's entry is a {entry.source or 'plain'} source, not a GitHub release")
    return _github_release(cache, url, entry, http)


def source_release(cache: GitCache, url: str, app: str, http: Http) -> Release:
    """The release reap installs for an app that has a source of its own in defaults.yaml instead of a pack entry (Obtainium),
    picked by that source's settings, at its tag's commit."""
    return _github_release(cache, url, entry_from_source(app, load_builtin().defaults["apps"][app]["source"]), http)


def _github_release(cache: GitCache, url: str, entry: PackEntry, http: Http) -> Release:
    try:
        found = resolve_github(entry, http)
    except ReapError as exc:
        raise ScanError(f"{entry.id}: {exc}") from exc
    return tag_release(cache, url, found.version)


def _repository(url: str) -> str:
    """owner/repo of a GitHub URL, lower-cased, without .git."""
    parts = [part for part in urlparse(url).path.split("/") if part]
    return "/".join(parts[:2]).removesuffix(".git").lower()
