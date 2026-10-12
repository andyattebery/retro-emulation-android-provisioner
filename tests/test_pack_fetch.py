import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.fetch import PACK_API, asset_name, fetch_pack
from tests.fakenet import FakeWeb

PACK = {"apps": [{"id": "a.b", "url": "https://github.com/o/r", "name": "A", "overrideSource": "GitHub",
                  "preferredApkIndex": 0, "additionalSettings": "{}"}], "settings": {}}


def release(tag):
    return json.dumps({"tag_name": tag, "assets": [
        {"name": f"obtainium-emulation-pack-{tag}.json", "browser_download_url": f"https://dl.example/std-{tag}.json"},
        {"name": f"obtainium-emulation-pack-dual-screen-{tag}.json", "browser_download_url": f"https://dl.example/dual-{tag}.json"},
    ]})


def test_asset_names():
    assert asset_name("v7.19.0", "standard") == "obtainium-emulation-pack-v7.19.0.json"
    assert asset_name("v7.19.0", "dual-screen") == "obtainium-emulation-pack-dual-screen-v7.19.0.json"


def test_latest_resolves_the_tag_and_caches_the_variant(tmp_path):
    web = FakeWeb({f"{PACK_API}/releases/latest": release("v7.19.0"), "https://dl.example/dual-v7.19.0.json": json.dumps(PACK)})
    pack = fetch_pack(Http(transport=web), tmp_path, "latest", "dual-screen")
    assert (pack.tag, pack.variant, pack.entries[0].id) == ("v7.19.0", "dual-screen", "a.b")
    assert (tmp_path / "v7.19.0" / "dual-screen.json").exists()


def test_a_cached_pinned_tag_needs_no_network(tmp_path):
    (tmp_path / "v7.18.0").mkdir()
    (tmp_path / "v7.18.0" / "standard.json").write_text(json.dumps(PACK), encoding="utf-8")
    pack = fetch_pack(Http(transport=FakeWeb({})), tmp_path, "v7.18.0", "standard")
    assert pack.tag == "v7.18.0"


def test_latest_reuses_the_cached_file_for_a_known_tag(tmp_path):
    (tmp_path / "v7.19.0").mkdir()
    (tmp_path / "v7.19.0" / "standard.json").write_text(json.dumps(PACK), encoding="utf-8")
    web = FakeWeb({f"{PACK_API}/releases/latest": release("v7.19.0")})
    fetch_pack(Http(transport=web), tmp_path, "latest", "standard")
    assert [url for url, _ in web.requests] == [f"{PACK_API}/releases/latest"]


def test_a_release_without_the_variant_is_an_error(tmp_path):
    web = FakeWeb({f"{PACK_API}/releases/tags/v1.0.0": json.dumps({"tag_name": "v1.0.0", "assets": []})})
    with pytest.raises(ResolveError, match="obtainium-emulation-pack-v1.0.0.json"):
        fetch_pack(Http(transport=web), tmp_path, "v1.0.0", "standard")
