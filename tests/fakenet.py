"""A stand-in for the network. Unknown URLs fail the test."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import BinaryIO

from reap.net import Response


@dataclass
class Page:
    body: bytes = b""
    status: int = 200
    headers: dict[str, str] = field(default_factory=dict)
    final_url: str | None = None


class FakeWeb:
    def __init__(self, pages: dict[str, Page | bytes | str]):
        self.pages = {
            url: page if isinstance(page, Page) else Page(page.encode() if isinstance(page, str) else page)
            for url, page in pages.items()
        }
        self.requests: list[tuple[str, dict[str, str]]] = []

    def __call__(self, request, sink: BinaryIO | None = None) -> Response:
        url = request.full_url
        headers = {k.lower(): v for k, v in request.header_items()}
        self.requests.append((url, headers))
        if url not in self.pages:
            raise AssertionError(f"FakeWeb: unexpected request {url}")
        page = self.pages[url]
        body = page.body
        if page.status == 304:
            body = b""
        if sink is not None:
            sink.write(body)
            body = b""
        return Response(page.status, page.final_url or url, {k.lower(): v for k, v in page.headers.items()}, body)
