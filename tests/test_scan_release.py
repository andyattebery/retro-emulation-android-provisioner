import json

import pytest

from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.release import pack_release
from tests.fakenet import FakeWeb


class Tags:
    """A cache whose tags are the names given; each commit is `<name>-commit`."""

    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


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


def test_a_missing_pack_entry_is_a_scanner_problem(tmp_path):
    with pytest.raises(ScanError, match="me.magnum.melondualds: not in pack v8.0.1"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z")], entries=()), tmp_path)


def test_a_release_without_an_apk_is_a_scanner_problem(tmp_path):
    entry = {**ENTRY, "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": False})}
    with pytest.raises(ScanError, match="me.magnum.melondualds: .*no release with a matching APK"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z", asset=False)], entries=(entry,)), tmp_path)


def test_an_entry_pointing_elsewhere_is_a_scanner_problem(tmp_path):
    entry = {**ENTRY, "url": "https://github.com/rafaelvcaetano/melonDS-android"}
    with pytest.raises(ScanError, match="points at https://github.com/rafaelvcaetano/melonDS-android, not"):
        pack_release(Tags(["0.8.0.rc2"]), FORK, "me.magnum.melondualds", web([release("0.8.0.rc2", "2026-09-25T09:25:00Z")], entries=(entry,)), tmp_path)
