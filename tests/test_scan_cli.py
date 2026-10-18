import io
import re
import types

from reap.appdata import Alternative, Build, Facts, Place, Reviewed, Scan, Key, load_mapping, load_stored, place_item, key_item
from reap.errors import ScanError
from reap.scan.cli import main
from reap.scan.release import highest_tag

URL = "https://example.invalid/app.git"


def scan_settings_txt(tree):
    keys, where = [], {}
    for number, line in enumerate(tree.read("settings.txt").splitlines(), 1):
        key, kind = line.split("=")
        keys.append(Key("app.cfg", (key,), kind))
        where[key_item("app.cfg", (key,))] = f"settings.txt:{number}"
    if not keys:
        raise ScanError("settings.txt: no keys found")
    places = {"app.cfg": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.cfg"),))}
    where[place_item("app.cfg")] = "Paths.java:1"
    where.update({"build": "build.gradle:1", "version": "VERSION:1"})
    return Scan(Facts(Build("com.example.app", None, 30), tree.read("VERSION").strip(), places, None, tuple(keys)), where)


FAKE = types.SimpleNamespace(SOURCE=URL, newest=lambda cache: highest_tag(cache, URL, r"v(\d+)"), scan=scan_settings_txt)
V1 = {"settings.txt": "speed=int\nturbo=bool\n", "VERSION": "1.0\n"}
V2 = {"settings.txt": "speed=int\nvsync=bool\n", "VERSION": "2.0\n"}


class FakeCache:
    """Each tag's commit is "<tag>-commit", so two tags' short ids differ; `releases` maps a tag to its files."""

    def __init__(self, releases):
        self.releases = releases

    def tags(self, url):
        return {tag: f"{tag}-commit" for tag in self.releases}

    def fetch(self, url, ref, commit):
        """Like GitCache.fetch: `commit` must be the one `tags` listed for `ref`."""
        if self.tags(url).get(ref.removeprefix("refs/tags/")) != commit:
            raise ScanError(f"{ref} moved between listing and fetching")
        return commit

    def read(self, url, commit, path):
        return self.releases[commit.removesuffix("-commit")].get(path)

    def paths(self, url, commit, prefix=""):
        return sorted(path for path in self.releases[commit.removesuffix("-commit")] if path.startswith(prefix))

    def fetch_files(self, url, ref, commit):
        pass


def run(tmp_path, cache, *argv, scanner=FAKE):
    out, err = io.StringIO(), io.StringIO()
    code = main(
        ["--workspace", str(tmp_path), *argv], out=out, err=err, cache=cache, scanners={"app": scanner}, data=tmp_path / "data"
    )
    return code, out.getvalue(), err.getvalue()


def apps_dir(tmp_path):
    return tmp_path / "data" / "apps"


def test_scan_with_no_stored_scan_asks_for_accept(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan")
    assert code == 0
    assert "app v1 (v1-comm) against no stored scan" in out
    assert "No stored scan yet: 2 keys in 1 place. Accept to store them." in out


def test_accept_stores_the_scan_and_reviewed(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    assert code == 0
    assert "app: accepted v1 (v1-comm): 2 keys in 1 place" in out
    stored = load_stored(apps_dir(tmp_path), "app")
    assert (stored.source.release, stored.source.commit, stored.facts.version) == ("v1", "v1-commit", "1.0")
    assert load_mapping(apps_dir(tmp_path), "app").reviewed == Reviewed("v1", "v1-commit", "1.0")


def test_scan_after_accept_reports_no_change(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app")
    assert code == 0
    assert out.endswith("No change.\n")


def test_a_new_release_reports_new_and_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan")
    assert code == 0
    assert "  New (1):\n    key app.cfg vsync (settings.txt:2)" in out
    assert "  Gone (1):\n    key app.cfg turbo (was in v1)" in out
    assert 'version: "1.0" -> "2.0" (VERSION:1)' in out


def test_accept_refuses_while_a_used_key_is_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    mapping = apps_dir(tmp_path) / "app.yaml"
    mapping.write_text(
        mapping.read_text(encoding="utf-8").replace(
            "settings: {}", "settings:\n  hotkeys.menu: {route: file, file: app.cfg, key: [turbo], encoder: keycode}"
        ),
        encoding="utf-8",
    )
    before = mapping.read_bytes()
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "accept", "app")
    assert code == 1
    assert "Broken (1):" in out
    assert "app: not accepted while anything is Broken" in out
    assert load_stored(apps_dir(tmp_path), "app").source.release == "v1"
    assert mapping.read_bytes() == before


def test_accept_with_no_stored_scan_refuses_a_used_key_the_scan_lacks(tmp_path):
    apps = apps_dir(tmp_path)
    apps.mkdir(parents=True)
    (apps / "app.yaml").write_text("settings:\n  hotkeys.menu: {route: file, file: app.cfg, key: [turbo], encoder: keycode}\n", encoding="utf-8")
    code, out, _err = run(tmp_path, FakeCache({"v2": V2}), "apps", "scan")
    assert code == 1
    assert "  Broken (1):\n    key app.cfg turbo (not in v2): a mapping uses it" in out
    assert "Accept to store them" not in out
    code, out, _err = run(tmp_path, FakeCache({"v2": V2}), "apps", "accept", "app")
    assert code == 1
    assert "  Broken (1):\n    key app.cfg turbo (not in v2): a mapping uses it" in out
    assert "app: not accepted while anything is Broken" in out
    assert not (apps / "app.scan.json").exists()


def test_accept_again_replaces_a_stored_scan_in_another_format(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    path = apps_dir(tmp_path) / "app.scan.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"format": 5,', '"format": 4,'), encoding="utf-8")
    code, _out, err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan")
    assert code == 1
    assert err.startswith("reap-scan: error: ")
    assert re.search(r"format 4.*accept the app again", err)
    code, out, err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "accept", "app")
    assert code == 0
    assert "app: the stored scan can't be read" in err
    assert "app: accepted v2 (v2-comm): 2 keys in 1 place" in out
    assert load_stored(apps_dir(tmp_path), "app").source.release == "v2"


def test_accept_writes_nothing_when_the_mapping_cant_take_reviewed(tmp_path):
    apps = apps_dir(tmp_path)
    apps.mkdir(parents=True)
    mapping = apps / "app.yaml"
    mapping.write_text("reviewed:\n  release: v0\n  commit: v0-commit\n  version: '0.9'\nsettings: {}\n", encoding="utf-8")
    before = mapping.read_bytes()
    code, _out, err = run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    assert code == 1
    assert "keep reviewed on one line" in err
    assert mapping.read_bytes() == before
    assert not (apps / "app.scan.json").exists()


def test_a_missing_file_is_a_scanner_problem_not_everything_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": {"VERSION": "2.0\n"}}), "apps", "scan")
    assert code == 1
    assert "Scanner problem (1):" in out
    assert "settings.txt isn't in" in out
    assert "Gone" not in out


def test_a_scan_with_no_keys_is_a_scanner_problem_not_everything_gone(tmp_path):
    def no_keys(read):
        places = {"app.cfg": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.cfg"),))}
        return Scan(Facts(Build("com.example.app", None, 30), read("VERSION").strip(), places, None, ()))

    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    keyless = types.SimpleNamespace(SOURCE=URL, newest=FAKE.newest, scan=no_keys)
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan", scanner=keyless)
    assert code == 1
    assert "  Scanner problem (1):\n    app's scanner found no keys" in out
    assert "Gone" not in out


def test_a_value_outside_the_schema_is_a_scanner_problem(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": {**V1, "settings.txt": "speed=integer\n"}}), "apps", "scan")
    assert code == 1
    assert "Scanner problem (1):" in out
    assert "type must be one of" in out


def test_reviewed_scan_reproduces(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 0
    assert "app v1: reproduces the stored scan" in out


def test_reviewed_scan_that_differs_fails(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    changed = {"v1": {**V1, "settings.txt": "speed=int\nturbo=int\n"}}
    code, out, _err = run(tmp_path, FakeCache(changed), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "doesn't reproduce the stored scan" in out
    assert '-    {"file": "app.cfg", "key": ["turbo"], "type": "bool"}' in out


def test_a_stored_scan_edited_in_its_own_form_doesnt_reproduce(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    path = apps_dir(tmp_path) / "app.scan.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"version": "1.0",', '"version": "1.1",'), encoding="utf-8")
    assert load_stored(apps_dir(tmp_path), "app").facts.version == "1.1"
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "app v1: the scan doesn't reproduce the stored scan, so the scanner or the stored scan has changed:" in out
    assert '-  "version": "1.1",' in out


def test_a_moved_tag_is_reported(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")

    class MovedTag(FakeCache):
        def tags(self, url):
            return {"v1": "elsewhere-commit"}

    code, out, _err = run(tmp_path, MovedTag({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "tag v1 now points at elsewhe, not the reviewed v1-comm" in out


def test_outside_a_source_checkout_is_an_error(tmp_path):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--repo", str(tmp_path), "apps", "scan"], out=out, err=err, cache=FakeCache({"v1": V1}), scanners={"app": FAKE})
    assert code == 1
    assert "no reap source checkout" in err.getvalue()


def test_an_unknown_app_is_an_error(tmp_path):
    code, _out, err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "nope")
    assert code == 1
    assert "reap-scan: error: unknown app nope; scanners exist for: app" in err
