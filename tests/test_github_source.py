import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.github import resolve_github
from reap.pack.model import PackEntry
from tests.fakenet import FakeWeb

API = "https://api.github.com/repos/o/r/releases"


def entry(**settings):
    base = {"fallbackToOlderReleases": True, "sortMethodChoice": "date"}
    base.update(settings)
    return PackEntry("org.example", "Example", "https://github.com/o/r", "GitHub", 0, base, False, {})


def rel(tag, date, *assets, prerelease=False, draft=False, name=None, body=""):
    return {"tag_name": tag, "name": name if name is not None else tag, "published_at": date,
            "prerelease": prerelease, "draft": draft, "body": body,
            "assets": [{"name": a, "browser_download_url": f"https://github.com/o/r/releases/download/{tag}/{a}"} for a in assets]}


def resolve(releases, latest=None, **settings):
    pages = {f"{API}?per_page=100": json.dumps(releases)}
    if latest is not None:
        pages[f"{API}/latest"] = json.dumps(latest)
    return resolve_github(entry(**settings), Http(transport=FakeWeb(pages)))


def test_newest_by_date_wins_regardless_of_api_order():
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "a-v1.apk"), rel("v2", "2026-02-01T00:00:00Z", "a-v2.apk")])
    assert found.version == "v2"
    assert [x.name for x in found.candidates] == ["a-v2.apk"]


def test_prereleases_and_drafts_are_skipped():
    found = resolve([
        rel("v3", "2026-03-01T00:00:00Z", "a.apk", prerelease=True),
        rel("v2", "2026-02-01T00:00:00Z", "a.apk", draft=True),
        rel("v1", "2026-01-01T00:00:00Z", "a.apk"),
    ], fallbackToOlderReleases=False)
    assert found.version == "v1"


def test_without_fallback_the_first_eligible_release_must_match():
    releases = [rel("v2", "2026-02-01T00:00:00Z", "notes.txt"), rel("v1", "2026-01-01T00:00:00Z", "a.apk")]
    with pytest.raises(ResolveError, match="no release"):
        resolve(releases, fallbackToOlderReleases=False)
    assert resolve(releases, fallbackToOlderReleases=True).version == "v1"


def test_apk_filter_applies_to_asset_names():
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "azahar-vanilla.apk", "azahar-other.apk")], apkFilterRegEx="vanilla")
    assert [x.name for x in found.candidates] == ["azahar-vanilla.apk"]


def test_bundles_stay_candidates():
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "a.xapk", "a.apk.sha256")])
    assert [x.name for x in found.candidates] == ["a.xapk"]


def test_title_filter_uses_tag_when_name_is_empty():
    found = resolve([
        rel("stable-2", "2026-02-01T00:00:00Z", "a.apk", name=""),
        rel("nightly-3", "2026-03-01T00:00:00Z", "a.apk", name=""),
    ], filterReleaseTitlesByRegEx="^stable")
    assert found.version == "stable-2"


def test_verify_latest_tag_puts_githubs_latest_first():
    older_but_latest = rel("v5", "2026-01-01T00:00:00Z", "a-v5.apk")
    newer = rel("v6-beta", "2026-02-01T00:00:00Z", "a-v6.apk")
    found = resolve([newer, older_but_latest], latest=older_but_latest, verifyLatestTag=True)
    assert found.version == "v5"


def test_verify_latest_tag_adds_a_latest_missing_from_the_list():
    latest = rel("v9", "2026-05-01T00:00:00Z", "a-v9.apk")
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "a-v1.apk")], latest=latest, verifyLatestTag=True)
    assert found.version == "v9"


def test_empty_version_tag_is_refused():
    with pytest.raises(ResolveError, match="no version tag"):
        resolve([rel("", "2026-01-01T00:00:00Z", "a.apk", name="")])


def test_missing_version_tag_is_refused():
    release = rel("v1", "2026-01-01T00:00:00Z", "a.apk", name=None)
    del release["tag_name"]
    release["name"] = None
    with pytest.raises(ResolveError, match="no version tag"):
        resolve([release])


def test_non_list_response_is_refused():
    pages = {f"{API}?per_page=100": json.dumps({"message": "API rate limit exceeded"})}
    with pytest.raises(ResolveError, match="no release list"):
        resolve_github(entry(), Http(transport=FakeWeb(pages)))
