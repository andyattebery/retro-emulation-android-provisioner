import urllib.request
from http.client import IncompleteRead, RemoteDisconnected
from types import SimpleNamespace

import pytest

from reap.errors import NetError
from reap.net import Http, _HttpsOnlyRedirects
from tests.fakenet import FakeWeb, Page

BROWSER_ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"


def is_desktop_chrome(agent: str) -> bool:
    return agent.startswith("Mozilla/5.0 (") and " Chrome/" in agent and agent.endswith(" Safari/537.36")


def test_a_plain_request_carries_browser_headers():
    web = FakeWeb({"https://example.org/": "hi"})
    Http(transport=web).get("https://example.org/")
    _url, headers = web.requests[0]
    assert is_desktop_chrome(headers["user-agent"]), headers["user-agent"]
    assert headers["accept"] == BROWSER_ACCEPT
    assert headers["accept-language"] == "en-US,en;q=0.9"


def test_a_callers_headers_replace_the_defaults_of_the_same_name():
    web = FakeWeb({"https://example.org/": "hi"})
    Http(transport=web).get("https://example.org/", {"User-Agent": "Obtainium/1.0", "accept-language": "de", "X-Thing": "1"})
    _url, headers = web.requests[0]
    assert headers["user-agent"] == "Obtainium/1.0"
    assert headers["accept-language"] == "de"
    assert headers["accept"] == BROWSER_ACCEPT
    assert headers["x-thing"] == "1"


def test_github_api_gets_the_token_and_accept_header():
    web = FakeWeb({"https://api.github.com/repos/a/b/releases": "[]"})
    Http(github_token="tok", transport=web).get_json("https://api.github.com/repos/a/b/releases")
    _url, headers = web.requests[0]
    assert headers["authorization"] == "Bearer tok"
    assert headers["accept"] == "application/vnd.github+json"
    assert is_desktop_chrome(headers["user-agent"]), headers["user-agent"]


def test_token_is_not_sent_elsewhere():
    web = FakeWeb({"https://example.org/": "x"})
    Http(github_token="tok", transport=web).get("https://example.org/")
    assert "authorization" not in web.requests[0][1]


def test_plain_http_is_refused():
    with pytest.raises(NetError, match="HTTPS"):
        Http(transport=FakeWeb({})).get("http://example.org/")


def test_redirect_to_http_is_refused():
    web = FakeWeb({"https://example.org/a": Page(b"x", final_url="http://example.org/a")})
    with pytest.raises(NetError, match="HTTPS"):
        Http(transport=web).get("https://example.org/a")


def test_redirect_handler_refuses_http_before_following():
    request = urllib.request.Request("https://example.org/a")
    with pytest.raises(NetError, match="HTTPS"):
        _HttpsOnlyRedirects().redirect_request(request, None, 302, "Found", {}, "http://example.org/b")


def test_redirect_handler_allows_https():
    request = urllib.request.Request("https://example.org/a")
    new = _HttpsOnlyRedirects().redirect_request(request, None, 302, "Found", {}, "https://example.org/b")
    assert new is not None and new.full_url == "https://example.org/b"


def test_redirect_to_another_host_drops_authorization():
    request = urllib.request.Request("https://api.github.com/a", headers={"Authorization": "Bearer tok", "X-Thing": "1"})
    new = _HttpsOnlyRedirects().redirect_request(request, None, 302, "Found", {}, "https://objects.example.org/b")
    assert not new.has_header("Authorization")
    assert new.get_header("X-thing") == "1"


def test_redirect_on_the_same_host_keeps_authorization():
    request = urllib.request.Request("https://api.github.com/a", headers={"Authorization": "Bearer tok"})
    new = _HttpsOnlyRedirects().redirect_request(request, None, 302, "Found", {}, "https://api.github.com/b")
    assert new.get_header("Authorization") == "Bearer tok"


def test_http_errors_raise_with_the_status():
    web = FakeWeb({"https://example.org/missing": Page(b"", status=404)})
    with pytest.raises(NetError, match="404"):
        Http(transport=web).get("https://example.org/missing")


def test_download_streams_to_a_file_and_passes_304(tmp_path):
    web = FakeWeb({
        "https://example.org/a.apk": Page(b"APK", headers={"ETag": '"v1"'}),
        "https://example.org/b.apk": Page(status=304),
    })
    http = Http(transport=web)
    first = http.download("https://example.org/a.apk", tmp_path / "a.part")
    assert (first.status, (tmp_path / "a.part").read_bytes(), first.headers["etag"]) == (200, b"APK", '"v1"')
    second = http.download("https://example.org/b.apk", tmp_path / "b.part", {"If-None-Match": '"v1"'})
    assert second.status == 304


class _BrokenBody:
    """An open response whose body read fails, as a dropped connection does."""

    status, headers = 200, {}

    def __init__(self, error):
        self.error = error

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def geturl(self):
        return "https://example.org/a.apk"

    def read(self, amt=None):
        raise self.error


@pytest.mark.parametrize("method", ["get", "download"])
@pytest.mark.parametrize(
    "error",
    [TimeoutError("The read operation timed out"), IncompleteRead(b"AP", 98)],
    ids=["timeout", "incomplete-read"],
)
def test_a_failed_body_read_raises_net_error(monkeypatch, tmp_path, error, method):
    monkeypatch.setattr("reap.net._opener", SimpleNamespace(open=lambda request, timeout: _BrokenBody(error)))
    args = (tmp_path / "a.part",) if method == "download" else ()
    with pytest.raises(NetError, match="https://example.org/a.apk"):
        getattr(Http(), method)("https://example.org/a.apk", *args)


def test_a_connection_dropped_before_the_headers_raises_net_error(monkeypatch):
    def dropped(request, timeout):
        raise RemoteDisconnected("Remote end closed connection without response")

    monkeypatch.setattr("reap.net._opener", SimpleNamespace(open=dropped))
    with pytest.raises(NetError, match="https://example.org/a.apk"):
        Http().get("https://example.org/a.apk")


def test_a_body_that_is_not_json_is_a_net_error_naming_the_url():
    web = FakeWeb({"https://api.github.com/repos/a/b/releases": "<html>rate limited</html>"})
    with pytest.raises(NetError, match="^https://api.github.com/repos/a/b/releases: the answer is not JSON"):
        Http(transport=web).get_json("https://api.github.com/repos/a/b/releases")


def test_a_link_with_a_non_ascii_character_is_a_net_error_naming_the_url(monkeypatch):
    """urllib refuses the request line before it connects; the socket stand-in proves nothing went out."""

    def no_network(*args, **kwargs):
        raise AssertionError("the test reached the network")

    monkeypatch.setattr("socket.create_connection", no_network)
    url = "https://www.ppsspp.example/files/ppsspp-ü.apk"
    with pytest.raises(NetError, match=f"^{url}: 'ascii' codec can't encode"):
        Http().get(url)


def test_a_net_error_from_the_opener_passes_through(monkeypatch):
    refused = NetError("refusing http://example.org/b: reap only uses HTTPS")

    def redirect_refused(request, timeout):
        raise refused

    monkeypatch.setattr("reap.net._opener", SimpleNamespace(open=redirect_refused))
    with pytest.raises(NetError) as caught:
        Http().get("https://example.org/a")
    assert caught.value is refused
