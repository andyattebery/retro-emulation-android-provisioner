import json

import pytest

from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.release import highest_tag, pack_release
from tests.fakenet import FakeWeb

PATTERN = r"v(\d+)\.(\d+)(?:\.(\d+))?"


class Tags:
    """A cache whose tags are the names given; each commit is `<name>-commit`."""

    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


def test_a_missing_third_number_counts_as_zero():
    release = highest_tag(Tags(["v1.20", "v1.20.4", "v1.19", "v1.5.4-1041-ga16a7f0"]), "https://example.invalid/app.git", PATTERN)
    assert (release.name, release.ref, release.commit) == ("v1.20.4", "refs/tags/v1.20.4", "v1.20.4-commit")


def test_a_two_part_tag_above_every_three_part_one_wins():
    assert highest_tag(Tags(["v1.20.4", "v1.21"]), "https://example.invalid/app.git", PATTERN).name == "v1.21"


def test_a_letter_after_the_number_comes_after_none():  # Dolphin's 2609, then its hotfixes 2609a and 2609b
    tags = Tags(["2609b", "2609", "2609a", "2606c", "5.0"])
    assert highest_tag(tags, "https://example.invalid/app.git", r"(\d{4})([a-z]?)").name == "2609b"
    assert highest_tag(Tags(["2609b", "2612"]), "https://example.invalid/app.git", r"(\d{4})([a-z]?)").name == "2612"


FORK = "https://github.com/SapphireRhodonite/WatermelonDS.git"
RELEASES = "https://api.github.com/repos/SapphireRhodonite/WatermelonDS/releases?per_page=100"
PACK_FILE = "https://example.invalid/obtainium-emulation-pack-v8.0.1.json"


def release(tag, date, prerelease=False, asset=True):
    assets = [{"name": f"WatermelonDS-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}] if asset else []
    return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": assets}


def pack(*entries):
    return json.dumps({"apps": list(entries)})


ENTRY = {
    "id": "me.magnum.melondualds",
    "name": "WatermelonDS",
    "url": "https://github.com/SapphireRhodonite/WatermelonDS",
    "overrideSource": "GitHub",
    "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True, "sortMethodChoice": "date"}),
    "allowIdChange": True,
}
LATEST = json.dumps({"tag_name": "v8.0.1", "assets": [{"name": "obtainium-emulation-pack-v8.0.1.json", "browser_download_url": PACK_FILE}]})


def web(releases, entries=(ENTRY,)):
    return Http(transport=FakeWeb({f"{PACK_API}/releases/latest": LATEST, PACK_FILE: pack(*entries), RELEASES: json.dumps(releases)}))


def test_pack_release_takes_the_entrys_github_pick(tmp_path):
    releases = [
        release("0.7.0", "2026-06-01T00:00:00Z"),
        release("0.8.0.rc2", "2026-09-25T09:25:00Z"),
        release("0.7.0.rc5", "2026-05-01T00:00:00Z", prerelease=True),
        release("0.8.0.rc3", "2026-10-01T00:00:00Z", prerelease=True),
    ]
    found = pack_release(Tags(["0.7.0", "0.7.0.rc5", "0.8.0.rc2", "0.8.0.rc3"]), FORK, "me.magnum.melondualds", web(releases), tmp_path)
    assert (found.name, found.ref, found.commit) == ("0.8.0.rc2", "refs/tags/0.8.0.rc2", "0.8.0.rc2-commit")


def test_a_newest_release_without_an_apk_falls_back_to_the_one_before(tmp_path):
    releases = [release("0.7.0", "2026-06-01T00:00:00Z"), release("0.8.0.rc2", "2026-09-25T09:25:00Z", asset=False)]
    found = pack_release(Tags(["0.7.0", "0.8.0.rc2"]), FORK, "me.magnum.melondualds", web(releases), tmp_path)
    assert (found.name, found.ref) == ("0.7.0", "refs/tags/0.7.0")


def test_a_missing_pack_entry_is_a_scanner_problem(tmp_path):
    with pytest.raises(ScanError, match="me.magnum.melondualds: not in pack v8.0.1"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z")], entries=()), tmp_path)


def test_a_pick_that_isnt_a_tag_is_a_scanner_problem(tmp_path):
    with pytest.raises(ScanError, match="no tag 0.9.0"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.9.0", "2026-10-01T00:00:00Z")]), tmp_path)


def test_a_release_without_an_apk_is_a_scanner_problem(tmp_path):
    entry = {**ENTRY, "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": False})}
    with pytest.raises(ScanError, match="me.magnum.melondualds: .*no release with a matching APK"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z", asset=False)], entries=(entry,)), tmp_path)


def test_an_entry_pointing_elsewhere_is_a_scanner_problem(tmp_path):
    entry = {**ENTRY, "url": "https://github.com/rafaelvcaetano/melonDS-android"}
    with pytest.raises(ScanError, match="points at https://github.com/rafaelvcaetano/melonDS-android, not"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z")], entries=(entry,)), tmp_path)
