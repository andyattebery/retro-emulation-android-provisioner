import urllib.request

import pytest

from reap import __version__
from reap.errors import NetError
from reap.net import Http, _HttpsOnlyRedirects, user_agent
from tests.fakenet import FakeWeb, Page


def test_user_agent_is_honest():
    assert user_agent() == f"reap/{__version__}"


def test_get_sends_reaps_user_agent_and_drops_any_other():
    web = FakeWeb({"https://example.org/": "hi"})
    Http(transport=web).get("https://example.org/", {"User-Agent": "Obtainium/1.0", "X-Thing": "1"})
    _url, headers = web.requests[0]
    assert headers["user-agent"] == f"reap/{__version__}"
    assert headers["x-thing"] == "1"


def test_github_api_gets_the_token_and_accept_header():
    web = FakeWeb({"https://api.github.com/repos/a/b/releases": "[]"})
    Http(github_token="tok", transport=web).get_json("https://api.github.com/repos/a/b/releases")
    _url, headers = web.requests[0]
    assert headers["authorization"] == "Bearer tok"
    assert headers["accept"] == "application/vnd.github+json"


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
