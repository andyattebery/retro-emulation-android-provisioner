import hashlib
import json
import os
import re
import sys

import pytest

from reap.errors import CacheError, NetError
from reap.install.cache import ApkCache
from reap.net import Http
from tests.fakenet import FakeWeb, Page

URL = "https://dl.example/app.apk"
OTHER = "https://dl.example/other.apk"


def test_first_fetch_downloads_and_names_by_hash(tmp_path):
    web = FakeWeb({URL: Page(b"APK1", headers={"ETag": '"e1"', "Content-Length": "4"})})
    path = ApkCache(tmp_path, Http(transport=web)).fetch(URL)
    assert path == tmp_path / f"{hashlib.sha256(b'APK1').hexdigest()}.apk"
    assert path.read_bytes() == b"APK1"


def test_revalidates_with_etag_and_reuses_on_304(tmp_path):
    ApkCache(tmp_path, Http(transport=FakeWeb({URL: Page(b"APK1", headers={"ETag": '"e1"'})}))).fetch(URL)
    web = FakeWeb({URL: Page(status=304)})
    path = ApkCache(tmp_path, Http(transport=web)).fetch(URL)
    assert path.read_bytes() == b"APK1"
    assert web.requests[0][1]["if-none-match"] == '"e1"'


def test_without_validators_it_downloads_again(tmp_path):
    ApkCache(tmp_path, Http(transport=FakeWeb({URL: Page(b"APK1")}))).fetch(URL)
    web = FakeWeb({URL: Page(b"APK2")})
    assert ApkCache(tmp_path, Http(transport=web)).fetch(URL).read_bytes() == b"APK2"
    assert "if-none-match" not in web.requests[0][1]


def test_forget_drops_the_entry_and_file(tmp_path):
    cache = ApkCache(tmp_path, Http(transport=FakeWeb({URL: Page(b"APK1", headers={"ETag": '"e1"'})})))
    path = cache.fetch(URL)
    cache.forget(URL)
    assert not path.exists()
    web = FakeWeb({URL: Page(b"APK1")})
    ApkCache(tmp_path, Http(transport=web)).fetch(URL)
    assert "if-none-match" not in web.requests[0][1]


@pytest.mark.parametrize(
    "page",
    [Page(b"Not Found", status=404), Page(b"APK", headers={"Content-Length": "100"}), Page(status=304)],
    ids=["http-error", "short-body", "304-with-nothing-cached"],
)
def test_a_failed_download_leaves_the_cache_as_it_was(tmp_path, page):
    ApkCache(tmp_path, Http(transport=FakeWeb({URL: Page(b"APK1", headers={"ETag": '"e1"'})}))).fetch(URL)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    with pytest.raises(NetError):
        ApkCache(tmp_path, Http(transport=FakeWeb({OTHER: page}))).fetch(OTHER)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


@pytest.mark.parametrize(
    "index",
    ["{not json", "[]", json.dumps({URL: {"etag": '"e1"'}})],
    ids=["not-json", "not-an-object", "entry-without-sha256"],
)
def test_a_corrupt_index_counts_as_missing_and_the_next_write_rebuilds_it(tmp_path, index):
    (tmp_path / "index.json").write_text(index, encoding="utf-8")
    web = FakeWeb({URL: Page(b"APK1")})
    cache = ApkCache(tmp_path, Http(transport=web))
    cache.forget(URL)
    assert cache.fetch(URL).read_bytes() == b"APK1"
    assert "if-none-match" not in web.requests[0][1]
    rebuilt = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert rebuilt[URL]["sha256"] == hashlib.sha256(b"APK1").hexdigest()


@pytest.mark.parametrize(
    "broken",
    [
        "a-file-in-its-place",
        pytest.param(
            "mode-000",
            marks=pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="root and Windows ignore mode 000"),
        ),
    ],
)
def test_a_broken_cache_folder_fails_the_app_not_the_run(tmp_path, broken):
    cache = tmp_path / "apks"
    if broken == "a-file-in-its-place":
        cache.write_text("not a folder")
    else:
        cache.mkdir()
        cache.chmod(0o000)
    try:
        with pytest.raises(CacheError, match=re.escape(f"{URL}: the APK cache can't be read or written (")):
            ApkCache(cache, Http(transport=FakeWeb({URL: Page(b"APK1")}))).fetch(URL)
    finally:
        if broken == "mode-000":
            cache.chmod(0o700)  # so that pytest can remove tmp_path
