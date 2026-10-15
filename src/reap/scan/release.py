"""Release rules: which release of an app's source is the newest (docs/topics/scanning.md#release-rules)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.errors import ScanError
from reap.scan.gitcache import GitCache


@dataclass(frozen=True)
class Release:
    name: str
    ref: str
    commit: str


def highest_tag(cache: GitCache, url: str, pattern: str) -> Release:
    """The tag whose numbers, read from `pattern`'s groups, are highest. v1.10.0 beats v1.9.0, and a group the
    tag leaves out (PPSSPP's two-part v1.20) counts as 0, so v1.20.4 beats v1.20 and v1.21 beats both."""
    best = None
    for name, commit in cache.tags(url).items():
        match = re.fullmatch(pattern, name)
        if match:
            key = tuple(int(group) if group is not None else 0 for group in match.groups())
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
