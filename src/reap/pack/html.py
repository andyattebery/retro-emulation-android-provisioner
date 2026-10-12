"""Port of Obtainium's HTML source getLatestAPKDetails (lib/app_sources/html.dart)."""

from __future__ import annotations

import re
from typing import Any, Sequence
from urllib.parse import unquote, urlparse

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.choose import Candidate, filter_apks, filter_by_arch
from reap.pack.github import Found
from reap.pack.links import Link, grab_links
from reap.pack.model import PackEntry

MAX_STEPS = 10


def _headers(settings: dict[str, Any]) -> dict[str, str]:
    headers = {}
    for item in settings.get("requestHeader") or []:
        line = (item or {}).get("requestHeader") or ""
        if line:
            name, _sep, value = line.partition(":")
            headers[name.strip()] = value.strip()
    return headers


def _arch(links: list[Link], abis: Sequence[str]) -> list[Link]:
    as_candidates = [Candidate(l.text, l.url) for l in links]
    kept = {c.url for c in filter_by_arch(as_candidates, abis)}
    return [l for l in links if l.url in kept]


def extract_version(regex: str | None, group: str | None, text: str) -> str | None:
    """Display only: reap compares versionCode (docs/topics/pack.md, version strings)."""
    if not regex:
        return None
    match = re.search(regex, text)
    if not match:
        return None
    if not group:
        return match.group(0)
    template = f"${group}" if re.fullmatch(r"\d+", group) else group
    tokens = re.findall(r"\$(\d+)", template)
    if not tokens:
        return None
    for token in tokens:
        template = template.replace(f"${token}", match.group(int(token)) or "")
    return template


def resolve_html(entry: PackEntry, http: Http, abis: Sequence[str]) -> Found:
    s = entry.settings
    headers = _headers(s)
    current = entry.url
    steps = [step for step in (s.get("intermediateLink") or []) if step.get("customLinkFilterRegex")][:MAX_STEPS]
    for step in steps:
        page = http.get(current, headers)
        links = grab_links(page.text(), current, step)
        if step.get("autoLinkFilterByArch") is True:
            links = _arch(links, abis)
        if not links:
            raise ResolveError(f"{entry.name}: no link matched `{step['customLinkFilterRegex']}` on {current}")
        current = links[-1].url
    page = http.get(current, headers)
    links = grab_links(page.text(), current, s)
    text_by_url = {l.url: l.text for l in links}
    kept = filter_apks([Candidate(l.url, l.url) for l in links], s.get("apkFilterRegEx"), s.get("invertAPKFilter"))
    links = [Link(c.url, text_by_url[c.url]) for c in kept]
    if not links:
        raise ResolveError(f"{entry.name}: no APK link on {current}")
    chosen = links[-1].url
    whole_page = page.text().replace("\r\n", "\n").replace("\n", "\\n")
    version = extract_version(
        s.get("versionExtractionRegEx"),
        s.get("matchGroupToUse"),
        whole_page if s.get("versionExtractWholePage") is True else unquote(chosen),
    )
    name = urlparse(chosen).path.rsplit("/", 1)[-1] or chosen
    return Found(version=version or "unknown", candidates=[Candidate(name, chosen)])
