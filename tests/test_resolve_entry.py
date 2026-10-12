import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.model import PackEntry
from reap.pack.resolve import Resolver
from tests.fakenet import FakeWeb

API = "https://api.github.com/repos/o/r/releases"


def gh_entry(index=0, **settings):
    base = {"fallbackToOlderReleases": True, "sortMethodChoice": "date", "autoApkFilterByArch": True}
    base.update(settings)
    return PackEntry("org.example", "Example", "https://github.com/o/r", "GitHub", index, base, False, {})


def release(tag, published, *names):
    return {"tag_name": tag, "name": tag, "published_at": published, "prerelease": False, "draft": False,
            "assets": [{"name": n, "browser_download_url": f"https://github.com/o/r/releases/download/{tag}/{n}"} for n in names]}


def web_with_assets(*names):
    return FakeWeb({f"{API}?per_page=100": json.dumps([release("v1", "2026-01-01T00:00:00Z", *names)])})


def test_arch_then_index_pick_one_apk():
    web = web_with_assets("app-arm64-v8a-release.apk", "app-armeabi-v7a-release.apk", "app-release.apk")
    resolution = Resolver(Http(transport=web)).resolve(gh_entry(), ("arm64-v8a",))
    assert resolution.file_name == "app-arm64-v8a-release.apk"
    assert resolution.version == "v1"


def test_preferred_index_after_filters():
    web = web_with_assets("a.apk", "b.apk", "c.apk")
    assert Resolver(Http(transport=web)).resolve(gh_entry(index=1), ("arm64-v8a",)).file_name == "b.apk"


def test_a_chosen_bundle_is_refused():
    with pytest.raises(ResolveError, match="split-APK bundle"):
        Resolver(Http(transport=web_with_assets("app.xapk"))).resolve(gh_entry(), ("arm64-v8a",))


def test_a_newest_bundle_does_not_fall_back_to_an_older_apk():
    releases = [release("v2", "2026-02-01T00:00:00Z", "app.xapk"), release("v1", "2026-01-01T00:00:00Z", "app.apk")]
    web = FakeWeb({f"{API}?per_page=100": json.dumps(releases)})
    with pytest.raises(ResolveError, match="split-APK bundle"):
        Resolver(Http(transport=web)).resolve(gh_entry(), ("arm64-v8a",))


def test_refused_entries_never_touch_the_network():
    entry = PackEntry("x", "X", "https://gitlab.com/o/r", "GitLab", 0, {"sortMethodChoice": "date"}, False, {})
    with pytest.raises(ResolveError, match="refused: source type GitLab"):
        Resolver(Http(transport=FakeWeb({}))).resolve(entry, ())


def test_track_only_entries_are_never_installed():
    entry = gh_entry(trackOnly=True)
    with pytest.raises(ResolveError, match="track-only"):
        Resolver(Http(transport=FakeWeb({}))).resolve(entry, ())


def test_results_are_memoised_for_the_run():
    web = web_with_assets("a.apk")
    resolver = Resolver(Http(transport=web))
    resolver.resolve(gh_entry(), ("arm64-v8a",))
    resolver.resolve(gh_entry(), ("arm64-v8a",))
    assert len(web.requests) == 1


def test_entries_with_different_settings_resolve_separately():
    resolver = Resolver(Http(transport=web_with_assets("a.apk", "b.apk")))
    a = resolver.resolve(gh_entry(apkFilterRegEx="a"), ("arm64-v8a",))
    b = resolver.resolve(gh_entry(apkFilterRegEx="b"), ("arm64-v8a",))
    assert a.url.endswith("/a.apk")
    assert b.url.endswith("/b.apk")
