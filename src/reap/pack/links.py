"""Port of grabLinksCommon from Obtainium's lib/app_sources/html.dart (docs/topics/pack.md, HTML)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cmp_to_key
from html.parser import HTMLParser
from typing import Any
from urllib.parse import unquote, urljoin, urlparse

from reap.pack.choose import is_apk_type
from reap.pack.compare import compare_alphanumeric

_URL_IN_TEXT = re.compile(r"""(?:(?:http|https|ftp)://)[^\s"'<>()\[\]{}]+""")
_TRAILING = re.compile(r"[.,;:!?]+$")
_ABSOLUTE = re.compile(r"^(https?|ftp)://", re.IGNORECASE)


@dataclass(frozen=True)
class Link:
    url: str
    text: str


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: list[tuple[str, list[str]]] = []
        self.attribute_values: list[str] = []
        self._open: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.attribute_values.extend(value for _name, value in attrs if value is not None)
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self._open = []
            self.anchors.append((href, self._open))

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._open = None

    def handle_data(self, data: str) -> None:
        if self._open is not None:
            self._open.append(data)


def _last_segment(url: str) -> str:
    return url.split("/")[-1]


def links_in_lines(text: str) -> list[Link]:
    found = []
    for match in _URL_IN_TEXT.finditer(text):
        url = _TRAILING.sub("", match.group(0))
        if url:
            found.append(Link(url, _last_segment(url)))
    return found


def _links_in_attributes(values: list[str], page_url: str) -> list[Link]:
    found = []
    for value in values:
        trimmed = value.strip()
        if not trimmed or not (_ABSOLUTE.match(trimmed) or trimmed.startswith("/")):
            continue
        resolved = urljoin(page_url, trimmed)
        if urlparse(resolved).scheme.lower() in ("http", "https", "ftp"):
            found.append(Link(resolved, _last_segment(resolved)))
    return found


def _json_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [s for item in value for s in _json_strings(item)]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _json_strings(item)]
    return []


def grab_links(body: str, page_url: str, settings: dict[str, Any]) -> list[Link]:
    collector = _Collector()
    collector.feed(body)
    collector.close()
    links = [
        Link(urljoin(page_url, href), "".join(parts) or _last_segment(href))
        for href, parts in collector.anchors
        if href
    ]
    outside = settings.get("matchLinksOutsideATags") is True
    if not links or outside:
        merged = {link.url: link for link in links}

        def add(found: list[Link]) -> None:
            for link in found:
                merged.setdefault(link.url, link)

        if not links:
            try:
                strings = _json_strings(json.loads(body))
                found = links_in_lines("\n".join(strings))
                if not found:
                    found = links_in_lines("\n".join(urljoin(page_url, s) for s in strings))
                add(found)
            except ValueError:
                add(links_in_lines(body))
        if outside:
            add(links_in_lines(body))
            add(_links_in_attributes(collector.attribute_values, page_url))
        links = list(merged.values())

    by_text = settings.get("filterByLinkText") is True
    regex = settings.get("customLinkFilterRegex") or ""
    if regex:
        pattern = re.compile(regex)
        links = [l for l in links if pattern.search(l.text if by_text else unquote(l.url))]
    else:
        links = [l for l in links if is_apk_type(urlparse((l.text if by_text else unquote(l.url)).strip()).path)]

    if settings.get("skipSort") is not True:
        if settings.get("sortByLastLinkSegment") is True:
            def key(link: Link) -> str:
                segments = [s for s in link.url.split("/") if s]
                return segments[-1] if segments else link.url
        else:
            def key(link: Link) -> str:
                return link.url
        links.sort(key=cmp_to_key(lambda a, b: compare_alphanumeric(key(a), key(b))))
    if settings.get("reverseSort") is True:
        links.reverse()
    return links
