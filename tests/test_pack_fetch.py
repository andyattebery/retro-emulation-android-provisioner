import json
import os
import re
import sys

import pytest

from reap.errors import CacheError, ResolveError
from reap.net import Http
from reap.pack.fetch import PACK_API, asset_name, fetch_pack
from tests.fakenet import FakeWeb

PACK = {"apps": [{"id": "a.b", "url": "https://github.com/o/r", "name": "A", "overrideSource": "GitHub",
                  "preferredApkIndex": 0, "additionalSettings": "{}"}], "settings": {}}


def release(tag):
    """A release as the pack has published them since v8.0.0: one file."""
    return json.dumps({"tag_name": tag, "assets": [
        {"name": f"obtainium-emulation-pack-{tag}.json", "browser_download_url": f"https://dl.example/std-{tag}.json"},
    ]})


def release_before_v8(tag):
    """A release before v8.0.0: a standard and a dual-screen file."""
    return json.dumps({"tag_name": tag, "assets": [
        {"name": f"obtainium-emulation-pack-{tag}.json", "browser_download_url": f"https://dl.example/std-{tag}.json"},
        {"name": f"obtainium-emulation-pack-dual-screen-{tag}.json", "browser_download_url": f"https://dl.example/dual-{tag}.json"},
    ]})


def test_asset_name():
    assert asset_name("v8.0.1") == "obtainium-emulation-pack-v8.0.1.json"


def test_latest_resolves_the_tag_takes_the_one_file_and_caches_it_by_tag(tmp_path):
    web = FakeWeb({f"{PACK_API}/releases/latest": release("v8.0.1"), "https://dl.example/std-v8.0.1.json": json.dumps(PACK)})
    pack = fetch_pack(Http(transport=web), tmp_path, "latest")
    assert (pack.tag, pack.entries[0].id) == ("v8.0.1", "a.b")
    assert [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()] == ["v8.0.1/pack.json"]


def test_a_pinned_tag_before_v8_takes_its_standard_file(tmp_path):
    dual = {"apps": [{"id": "dual.only", "url": "https://github.com/o/d", "overrideSource": "GitHub"}]}
    web = FakeWeb({
        f"{PACK_API}/releases/tags/v7.19.0": release_before_v8("v7.19.0"),
        "https://dl.example/std-v7.19.0.json": json.dumps(PACK),
        "https://dl.example/dual-v7.19.0.json": json.dumps(dual),
    })
    pack = fetch_pack(Http(transport=web), tmp_path, "v7.19.0")
    assert [e.id for e in pack.entries] == ["a.b"]
    assert "https://dl.example/dual-v7.19.0.json" not in [url for url, _ in web.requests]


def test_a_cached_pinned_tag_needs_no_network(tmp_path):
    (tmp_path / "v7.18.0").mkdir()
    (tmp_path / "v7.18.0" / "pack.json").write_text(json.dumps(PACK), encoding="utf-8")
    pack = fetch_pack(Http(transport=FakeWeb({})), tmp_path, "v7.18.0")
    assert pack.tag == "v7.18.0"


def test_latest_reuses_the_cached_file_for_a_known_tag(tmp_path):
    (tmp_path / "v8.0.1").mkdir()
    (tmp_path / "v8.0.1" / "pack.json").write_text(json.dumps(PACK), encoding="utf-8")
    web = FakeWeb({f"{PACK_API}/releases/latest": release("v8.0.1")})
    fetch_pack(Http(transport=web), tmp_path, "latest")
    assert [url for url, _ in web.requests] == [f"{PACK_API}/releases/latest"]


def test_a_release_without_the_file_is_an_error(tmp_path):
    web = FakeWeb({f"{PACK_API}/releases/tags/v1.0.0": json.dumps({"tag_name": "v1.0.0", "assets": []})})
    with pytest.raises(ResolveError, match="obtainium-emulation-pack-v1.0.0.json"):
        fetch_pack(Http(transport=web), tmp_path, "v1.0.0")


def test_a_non_json_asset_is_an_error_and_is_not_cached(tmp_path):
    web = FakeWeb({
        f"{PACK_API}/releases/tags/v7.19.0": release("v7.19.0"),
        "https://dl.example/std-v7.19.0.json": "<html>rate limited</html>",
    })
    with pytest.raises(ResolveError, match="obtainium-emulation-pack-v7.19.0.json"):
        fetch_pack(Http(transport=web), tmp_path, "v7.19.0")
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == []


@pytest.mark.parametrize("bad", ["", ".", "..", "../x", "a/b", "a\\b"])
def test_an_unsafe_configured_version_is_refused_before_any_request(tmp_path, bad):
    web = FakeWeb({})
    with pytest.raises(ResolveError, match="unsafe pack tag"):
        fetch_pack(Http(transport=web), tmp_path, bad)
    assert web.requests == []


def test_an_unsafe_tag_name_from_the_api_is_refused_and_nothing_is_written(tmp_path):
    web = FakeWeb({f"{PACK_API}/releases/tags/v1.0.0": json.dumps({"tag_name": "../evil", "assets": []})})
    with pytest.raises(ResolveError, match="unsafe pack tag"):
        fetch_pack(Http(transport=web), tmp_path, "v1.0.0")
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == []
    assert not (tmp_path.parent / "evil").exists()


@pytest.mark.parametrize("answer", [
    {"name": "v7.19.0"},
    [],
    {"tag_name": "v7.19.0", "assets": [{"name": "obtainium-emulation-pack-v7.19.0.json"}]},
], ids=["no-tag", "not-an-object", "asset-without-url"])
def test_a_release_reap_cant_read_is_an_error_naming_the_url(tmp_path, answer):
    url = f"{PACK_API}/releases/tags/v7.19.0"
    with pytest.raises(ResolveError, match=f"^{url}: not a release reap can read"):
        fetch_pack(Http(transport=FakeWeb({url: json.dumps(answer)})), tmp_path, "v7.19.0")


@pytest.mark.parametrize("body", [[], {"settings": {}}, {"apps": {}}], ids=["a-list", "no-apps", "apps-not-a-list"])
def test_a_pack_file_without_a_list_of_apps_is_an_error_naming_the_file(tmp_path, body):
    web = FakeWeb({f"{PACK_API}/releases/tags/v7.19.0": release("v7.19.0"), "https://dl.example/std-v7.19.0.json": json.dumps(body)})
    with pytest.raises(ResolveError, match="pack file obtainium-emulation-pack-v7.19.0.json for v7.19.0 has no list of apps"):
        fetch_pack(Http(transport=web), tmp_path, "v7.19.0")


@pytest.mark.parametrize("version", ["latest", "v7.19.0"])  # a pinned version is looked up in the cache before any request
@pytest.mark.parametrize(
    "broken",
    [
        "a-file-in-its-place",
        pytest.param(
            "mode-000",
            marks=pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="root and Windows ignore mode 000"),
        ),
        "a-folder-in-place-of-the-pack-file",
    ],
)
def test_a_broken_cache_folder_stops_the_device_not_the_run(tmp_path, broken, version):
    cache = tmp_path / "packs"
    if broken == "a-file-in-its-place":
        cache.write_text("not a folder")
    elif broken == "mode-000":
        cache.mkdir()
        cache.chmod(0o000)
    else:  # the cache-hit check finds it, and reading it fails
        (cache / "v7.19.0" / "pack.json").mkdir(parents=True)
    web = FakeWeb({
        f"{PACK_API}/releases/latest": release("v7.19.0"),
        f"{PACK_API}/releases/tags/v7.19.0": release("v7.19.0"),
        "https://dl.example/std-v7.19.0.json": json.dumps(PACK),
    })
    try:
        with pytest.raises(CacheError, match=re.escape("the pack cache can't be read or written (")):
            fetch_pack(Http(transport=web), cache, version)
    finally:
        if broken == "mode-000":
            cache.chmod(0o700)  # so that pytest can remove tmp_path
