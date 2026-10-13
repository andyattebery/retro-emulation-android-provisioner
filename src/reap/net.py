"""reap's only HTTP client: HTTPS only, honest User-Agent (docs/topics/pack.md#http)."""

from __future__ import annotations

import http.client
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Callable
from urllib.parse import urlparse

import reap
from reap.errors import NetError

_TIMEOUT = 60
_CHUNK = 1 << 16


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


def user_agent() -> str:
    return f"reap/{reap.__version__}" + (f" (+{reap.PROJECT_URL})" if reap.PROJECT_URL else "")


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
    def __init__(self, agent: str | None = None, github_token: str | None = None, transport: Transport | None = None):
        self._user_agent = agent or user_agent()
        self._token = github_token if github_token is not None else os.environ.get("GITHUB_TOKEN") or None
        self._transport = transport or _urllib_transport

    @property
    def has_token(self) -> bool:
        return bool(self._token)

    def _request(self, url: str, headers: dict[str, str] | None) -> urllib.request.Request:
        _require_https(url)
        merged = {k: v for k, v in (headers or {}).items() if k.lower() != "user-agent"}
        merged["User-Agent"] = self._user_agent
        if urlparse(url).hostname == "api.github.com":
            merged["Accept"] = "application/vnd.github+json"
            if self._token:
                merged["Authorization"] = f"Bearer {self._token}"
        return urllib.request.Request(url, headers=merged)

    def _send(self, url: str, headers: dict[str, str] | None, sink: BinaryIO | None) -> Response:
        response = self._transport(self._request(url, headers), sink)
        _require_https(response.url)
        if response.status >= 400:
            raise NetError(f"{url}: HTTP {response.status}")
        return response

    def get(self, url: str, headers: dict[str, str] | None = None) -> Response:
        return self._send(url, headers, None)

    def get_json(self, url: str, headers: dict[str, str] | None = None) -> Any:
        return self.get(url, headers).json()

    def download(self, url: str, dest: Path, headers: dict[str, str] | None = None) -> Response:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as sink:
            return self._send(url, headers, sink)
