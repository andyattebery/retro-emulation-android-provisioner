"""A frontend's own list of themes and a theme downloaded from it, with a stand-in for the network (docs/topics/writing.md#a-theme-from-the-frontends-list)."""

import io
import json
import os
import threading
import zipfile

import pytest

from reap.appdata import Apps
from reap.errors import ThemeError
from reap.net import Http
from reap.themelist import Listed, ThemeList
from tests.apkbuild import make_zip
from tests.fakenet import FakeWeb, Page

ADDRESS = "https://gitlab.com/es-de/themes/themes-list.git"
LIST = "https://gitlab.com/es-de/themes/themes-list/-/raw/HEAD/themes.json"
GITHUB = "https://github.com/someone/made-up-es-de/archive/HEAD.zip"
XML = "capabilities.xml"
TOP = "made-up-es-de-0123abc"
FILES = {f"{TOP}/{XML}": b"<themeCapabilities/>", f"{TOP}/art/snes.svg": b"<svg/>", f"{TOP}/.gitignore": b"x"}
ON_ES_DE = "https://git.es-de.org/themes/modern-es-de.git"


def listing(*themes, android=()):
    def entries(pairs):
        return [{"name": "A Title", "reponame": name, "url": url, "variants": ["Grid Covers"]} for name, url in pairs]

    return json.dumps({"latestStableRelease": "52", "themes": entries(themes or [("made-up-es-de", "https://github.com/someone/made-up-es-de.git")]),
                       "themesAndroid": entries(android)})


def lists(tmp_path, pages):
    web, said = FakeWeb(pages), []
    made = ThemeList(Http("a-token", transport=web), tmp_path / "themes", said.append)
    made.web, made.said = web, said
    return made


def find(made, name="made-up-es-de"):
    return made.find("esde", ADDRESS, name, XML)


def download(made, name="made-up-es-de"):
    return made.download("esde", find(made, name), XML, planning=True)


def under(folder):
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())


def test_the_address_in_the_stored_scan_is_of_a_list_reap_can_read(tmp_path):
    made = lists(tmp_path, {LIST: listing()})
    assert made.find("esde", Apps().stored("esde").facts.themes.list_, "made-up-es-de", XML) is not None


def test_a_theme_is_downloaded_once_and_kept(tmp_path):
    made = lists(tmp_path, {LIST: listing(), GITHUB: make_zip(FILES)})
    found = find(made, "Made-Up-ES-DE")
    assert found == Listed("made-up-es-de", None, "https://github.com/someone/made-up-es-de.git", "A Title")
    folder, where = made.download("esde", found, XML, planning=True)
    assert (folder, where) == (tmp_path / "themes" / "esde" / "made-up-es-de", "github.com/someone/made-up-es-de")
    assert under(tmp_path / "themes") == [f"esde/made-up-es-de/{name}" for name in (".gitignore", "art/snes.svg", XML)]
    assert made.said == ["downloading the theme made-up-es-de from github.com, which can take minutes"]
    assert not any("authorization" in headers for _url, headers in made.web.requests)
    later = lists(tmp_path, {})  # a later run asks for nothing, the list included
    assert find(later, "MADE-UP-es-de") == Listed("made-up-es-de", folder)


def test_each_part_of_the_list_and_each_host_reap_has_code_for(tmp_path):
    made = lists(tmp_path, {
        LIST: listing(android=[("other-es-de", "https://gitlab.com/a/group/other-es-de.git")]),
        "https://gitlab.com/a/group/other-es-de/-/archive/HEAD/other-es-de-HEAD.zip": make_zip(FILES),
    })
    assert download(made, "other-es-de")[1] == "gitlab.com/a/group/other-es-de"


def test_a_name_the_list_doesnt_have_is_none_and_the_list_is_asked_once(tmp_path):
    made = lists(tmp_path, {LIST: listing()})
    assert find(made, "A Title") is None and find(made, "nowhere") is None  # its titles are for people
    assert made.titled(ADDRESS, "a title") == "made-up-es-de" and made.titled(ADDRESS, "nowhere") is None
    assert [url for url, _headers in made.web.requests] == [LIST] and not (tmp_path / "themes").exists()


@pytest.mark.parametrize("page, why", [
    (Page(status=503), f"{LIST}: HTTP 503"),
    (Page(b"<html>sign in</html>"), "the answer is not JSON"),
    (Page(b'{"themes": {}}'), "it isn't a list of themes"),
    (Page(b"[]"), "it isn't a list of themes"),
    (Page(b"[" * 200_000), "recursion"),
    (Page(b'{"themes": [{"folder": "made-up-es-de", "url": "https://github.com/someone/made-up-es-de.git"}]}'), "it isn't a list of themes"),
    (Page(listing().replace('"themesAndroid": []', '"themesAndroid": {}')), "it isn't a list of themes"),
])
def test_a_list_that_cant_be_read_says_why_and_is_asked_once(tmp_path, page, why):
    made = lists(tmp_path, {LIST: page})
    for name in ("made-up-es-de", "other-es-de"):
        with pytest.raises(ThemeError) as caught:
            find(made, name)
        assert str(caught.value).startswith(f"{name} isn't on the device or in themes/, and esde's theme list, which may have it, can't be read: ")
        assert why in str(caught.value)
    assert len(made.web.requests) == 1


def test_an_entry_without_a_name_or_an_address_is_passed_over(tmp_path):
    entries = [None, {"reponame": "made-up-es-de"}, {"reponame": 5, "url": "x"}, {"reponame": "made-up-es-de", "url": "https://github.com/someone/made-up-es-de.git"}]
    assert find(lists(tmp_path, {LIST: json.dumps({"themes": entries})})).address


def linked():
    entry = zipfile.ZipInfo(f"{TOP}/art/link.svg")
    entry.external_attr = 0o120777 << 16
    return entry


def zipped(*entries):
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w") as bundle:
        for name, data in (*FILES.items(), *entries):
            bundle.writestr(name, data)
    return held.getvalue()


def spoiled():
    """A whole archive but for one byte of a file's text."""
    return make_zip(FILES).replace(b"<svg/>", b"<sVg/>")


@pytest.mark.parametrize("page, why", [
    (Page(status=404), f"{GITHUB}: HTTP 404"),
    (Page(status=429), f"{GITHUB}: HTTP 429"),
    (Page(make_zip(FILES), headers={"Content-Length": "100000"}), "of 100000 bytes"),
    (Page(make_zip(FILES)[:-40]), "can't be unpacked"),
    (Page(b"<html>busy</html>"), "can't be unpacked"),
    (Page(spoiled()), "can't be unpacked"),
    (Page(make_zip({f"{TOP}/theme/{XML}": b"<themeCapabilities/>"})), f"it has no {XML} at its top, so it is no theme to esde"),
    (Page(zipped((f"{TOP}/../../../out.txt", b"x"))), "a path that reap won't follow"),
    (Page(zipped(("/out.txt", b"x"))), "a path that reap won't follow"),
    (Page(zipped((f"{TOP}/a\\..\\out.txt", b"x"))), "a path that reap won't follow"),
    (Page(zipped((f"{TOP}/C:out.txt", b"x"))), "a path that reap won't follow"),
    (Page(zipped(("other/theme.xml", b"x"))), "'other/theme.xml' beside the theme's folder"),
    (Page(zipped((f"{TOP}/art", b"x"))), "what came has a file and a folder of one name"),
    (Page(zipped((linked(), b"../other.svg"))), "holds a link, 'made-up-es-de-0123abc/art/link.svg'"),
    (Page(zipped(("out.txt", b"x"))), "beside the theme's folder"),
    (Page(make_zip({XML: b"<themeCapabilities/>"})), f"its archive has '{XML}' beside the theme's folder"),
])
def test_a_download_that_fails_leaves_nothing_and_is_tried_once_in_a_run(tmp_path, page, why):
    made = lists(tmp_path, {LIST: listing(), GITHUB: page})
    for _device in range(2):
        with pytest.raises(ThemeError) as caught:
            download(made)
        assert str(caught.value).startswith("made-up-es-de can't be downloaded: ") and why in str(caught.value)
    assert [url for url, _headers in made.web.requests] == [LIST, GITHUB]
    assert [path for path in tmp_path.rglob("*") if path.is_file()] == [] and list((tmp_path / "themes").glob("esde.part*")) == []
    again = lists(tmp_path, {LIST: listing(), GITHUB: make_zip(FILES)})
    assert download(again)[0].is_dir()


def test_what_a_killed_run_left_goes_a_day_later_and_one_still_at_work_is_left(tmp_path):
    old, busy = tmp_path / "themes" / "esde.part-old", tmp_path / "themes" / "esde.part-busy"
    for part in (old, busy):
        (part / "made-up-es-de").mkdir(parents=True)
        (part / "made-up-es-de" / "left.png").write_bytes(b"x")
    os.utime(old, (0, 0))
    folder, _where = download(lists(tmp_path, {LIST: listing(), GITHUB: make_zip(FILES)}))
    assert "left.png" not in under(folder) and not old.exists() and under(busy) == ["made-up-es-de/left.png"]


def test_two_runs_at_once_both_end_with_a_whole_theme(tmp_path):
    both, got = threading.Barrier(2, timeout=10), []

    class Together(FakeWeb):
        def __call__(self, request, sink=None):
            answer = super().__call__(request, sink)
            if request.full_url == GITHUB:
                both.wait()  # each has its archive, and neither has unpacked it
            return answer

    def one():
        made = ThemeList(Http(transport=Together({LIST: listing(), GITHUB: make_zip(FILES)})), tmp_path / "themes", lambda text: None)
        got.append(download(made)[0])

    runs = [threading.Thread(target=one) for _ in range(2)]
    for run in runs:
        run.start()
    for run in runs:
        run.join()
    assert got == [tmp_path / "themes" / "esde" / "made-up-es-de"] * 2
    assert under(tmp_path / "themes") == [f"esde/made-up-es-de/{name}" for name in (".gitignore", "art/snes.svg", XML)]


def test_a_theme_that_cant_be_given_its_name_is_no_theme(tmp_path, monkeypatch):
    def refuse(old, new):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr("reap.themelist.os.rename", refuse)
    with pytest.raises(ThemeError, match="can't be read or written: .*Permission denied"):
        download(lists(tmp_path, {LIST: listing(), GITHUB: make_zip(FILES)}))
    assert under(tmp_path) == []


def test_only_plan_downloads(tmp_path):
    made = lists(tmp_path, {LIST: listing()})
    with pytest.raises(ThemeError, match="the plan didn't download it; run plan again"):
        made.download("esde", find(made), XML, planning=False)
    assert len(made.web.requests) == 1


def test_a_cache_that_cant_be_written_or_read_says_so(tmp_path):
    (tmp_path / "themes").mkdir()
    (tmp_path / "themes" / "esde").write_bytes(b"a file")
    made = lists(tmp_path, {LIST: listing()})
    with pytest.raises(ThemeError, match="made-up-es-de can't be downloaded: reap's folder for it can't be read or written: "):
        download(made)  # before it asks for hundreds of MB
    assert len(made.web.requests) == 1


def test_a_download_that_is_stopped_leaves_nothing(tmp_path):
    made = lists(tmp_path, {LIST: listing()})
    found, asked = find(made), made.web

    def stopped(request, sink=None):
        sink.write(b"PK")
        raise KeyboardInterrupt

    made._http = Http(transport=stopped)
    with pytest.raises(KeyboardInterrupt):
        made.download("esde", found, XML, planning=True)
    assert len(asked.requests) == 1 and under(tmp_path) == []


@pytest.mark.parametrize("url, why", [
    (ON_ES_DE, "it is on git.es-de.org, which reap can't download from. Put its folder in themes/ in your workspace, as this does there:"
               f" git clone {ON_ES_DE} themes/made-up-es-de"),
    ("http://github.com/someone/made-up-es-de.git", "isn't the address of a repository that reap can follow"),
    ("https://github.com/someone/../made-up-es-de", "isn't the address of a repository that reap can follow"),
    ("https://github.com.example.org/someone/made-up-es-de.git", "it is on github.com.example.org, which reap can't download from"),
])
def test_an_address_reap_cant_download_from_is_asked_for_nothing(tmp_path, url, why):
    made = lists(tmp_path, {LIST: listing(("made-up-es-de", url))})
    with pytest.raises(ThemeError, match="made-up-es-de can't be downloaded: ") as caught:
        download(made)
    assert why in str(caught.value) and len(made.web.requests) == 1 and made.said == []


def test_a_list_on_a_host_reap_has_no_code_for(tmp_path):
    with pytest.raises(ThemeError, match="can't be read: it is on git.es-de.org, which reap can't read one from"):
        lists(tmp_path, {}).find("esde", "https://git.es-de.org/themes/themes-list.git", "made-up-es-de", XML)


def test_a_name_that_is_no_folders_is_refused(tmp_path):
    made = lists(tmp_path, {LIST: listing(("../made-up", "https://github.com/someone/made-up-es-de.git"))})
    with pytest.raises(ThemeError, match="its name in the list is no folder's"):
        download(made, "../made-up")


def test_a_kept_folder_that_is_no_theme_any_more_is_said(tmp_path):
    kept = tmp_path / "themes" / "esde" / "made-up-es-de"
    kept.mkdir(parents=True)
    with pytest.raises(ThemeError, match="has no capabilities.xml; remove that folder, and reap downloads it again"):
        find(lists(tmp_path, {}))
