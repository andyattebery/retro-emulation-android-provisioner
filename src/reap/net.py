"""reap's only HTTP client: HTTPS only, browser headers (docs/topics/pack.md#http)."""

from __future__ import annotations

import http.client
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Callable
from urllib.parse import urlparse

from reap.errors import NetError

_TIMEOUT = 60
_CHUNK = 1 << 16

# What a desktop browser sends. dolphin-emu.org answers 403 to less (docs/topics/pack.md#http).
BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
GITHUB_ACCEPT = "application/vnd.github+json"
_UNSENDABLE = re.compile(r"[\r\n]|[^\x00-\xff]")  # http.client refuses a header with one of these, and its error quotes the whole header


@dataclass(frozen=True)
class Response:
    status: int
    url: str
    headers: dict[str, str]
    body: bytes

    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    def json(self) -> Any:
        try:
            return json.loads(self.body)
        except ValueError as exc:
            raise NetError(f"{self.url}: the answer is not JSON ({exc})") from exc


Transport = Callable[[urllib.request.Request, "BinaryIO | None"], Response]


def _require_https(url: str) -> None:
    if urlparse(url).scheme.lower() != "https":
        raise NetError(f"refusing {url}: reap only uses HTTPS")


class _HttpsOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """Refuse a redirect to a non-HTTPS URL before it is followed; drop Authorization when the host changes."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_https(newurl)
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urlparse(newurl).hostname != urlparse(req.full_url).hostname:
            new.remove_header("Authorization")
        return new


_opener = urllib.request.build_opener(_HttpsOnlyRedirects)

# What urllib lets through unwrapped once a connection is up: a socket or TLS error (a timeout, a reset), or
# a response cut off or malformed (IncompleteRead, RemoteDisconnected).
_READ_ERRORS = (OSError, http.client.HTTPException)


def _urllib_transport(request: urllib.request.Request, sink: BinaryIO | None = None) -> Response:
    try:
        response = _opener.open(request, timeout=_TIMEOUT)
    except urllib.error.HTTPError as exc:
        headers = {k.lower(): v for k, v in (exc.headers or {}).items()}
        return Response(exc.code, exc.geturl() or request.full_url, headers, b"")
    except urllib.error.URLError as exc:
        raise NetError(f"{request.full_url}: {exc.reason}") from exc
    except (*_READ_ERRORS, ValueError) as exc:  # ValueError: a URL urllib can't send, such as one with a non-ASCII character
        raise NetError(f"{request.full_url}: {exc}") from exc
    with response:
        headers = {k.lower(): v for k, v in response.headers.items()}
        try:
            if sink is None:
                return Response(response.status, response.geturl(), headers, response.read())
            while chunk := response.read(_CHUNK):
                sink.write(chunk)
        except _READ_ERRORS as exc:
            raise NetError(f"{request.full_url}: {exc}") from exc
        return Response(response.status, response.geturl(), headers, b"")


class Http:
    def __init__(self, github_token: str | None = None, transport: Transport | None = None):
        self._token = github_token if github_token is not None else os.environ.get("GITHUB_TOKEN") or None
        self._transport = transport or _urllib_transport

    @property
    def has_token(self) -> bool:
        return bool(self._token)

    def with_token(self, token: str) -> Http:
        """The same client with another GitHub token in place of its own, which these requests never use."""
        return Http(token, self._transport)

    def _request(self, url: str, headers: dict[str, str] | None) -> urllib.request.Request:
        _require_https(url)
        # add_header, which Request calls for each of these in turn, replaces a header of the same name in any case.
        request = urllib.request.Request(url, headers={**BROWSER_HEADERS, **(headers or {})})
        if urlparse(url).hostname == "api.github.com":
            request.add_header("Accept", GITHUB_ACCEPT)
            if self._token:
                if _UNSENDABLE.search(self._token):
                    raise NetError(f"{url}: not sent: the GitHub token holds a line break or a character no header can")
                request.add_header("Authorization", f"Bearer {self._token}")
        return request

    def _send(self, url: str, headers: dict[str, str] | None, sink: BinaryIO | None) -> Response:
        response = self._transport(self._request(url, headers), sink)
        _require_https(response.url)
        if response.status >= 400:
            raise NetError(f"{url}: HTTP {response.status}", response.status)
        return response

    def get(self, url: str, headers: dict[str, str] | None = None) -> Response:
        return self._send(url, headers, None)

    def get_json(self, url: str, headers: dict[str, str] | None = None) -> Any:
        return self.get(url, headers).json()

    def download(self, url: str, dest: Path, headers: dict[str, str] | None = None) -> Response:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as sink:
            return self._send(url, headers, sink)
