# ES-DE's theme, fetched: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development or superpowers:executing-plans, task by task. Steps use `- [ ]`.

**Goal:** a theme named in `apps.esde.theme` that is neither on the handheld nor in the workspace's `themes/` is downloaded from ES-DE's own theme list, then copied and chosen.

**Architecture:** `reap.themelist` (new, layer 2, beside `reap.buildbot`) reads the list whose address is in ES-DE's stored scan, and keeps a theme's archive unpacked in
`var/cache/themes/<app>/<theme>/`. `settings/theme.py` asks it after the device and `themes/`, and hands the folder to piece 5's copy, which doesn't change. `plan` does the
downloading, as it does an app's APK: the choices and the room are known only from the theme. The settings step holds one `ThemeList` for the run.

**Tech stack:** Python 3.11+, pytest, `reap.net.Http`, the repo's stand-ins (`tests/fakenet.py`, `tests/fakes.py`).

**Spec:** `plans/2026-12-31-esde-settings-design.md`, piece 6; the docs are written already: `docs/topics/writing.md`, "A theme from the frontend's list".

## Global constraints

- Only piece 6: how a theme is copied and chosen stays as it is, and nothing is left as changed on the device (4).
- No address is typed but a host's form of one: the list's own is the stored scan's. Code for `github.com` and `gitlab.com`; any other host is a problem that says to use `themes/`.
- The head is taken once and kept. No look for a newer one. Never over a theme that is on the device.
- Nothing half-fetched is ever under a theme's name: `var/cache/themes/<app>.part/`, then one rename.
- A choice is checked against the theme's `capabilities.xml`, never against the list.
- No token but the one `reap.net` sends to GitHub's API, which this never asks.
- No code outside the scanner names ES-DE. Code imports from a lower layer only. No backslash inside an f-string's braces (Python 3.11).
- No stored-file format number moves and the stored scan doesn't change. No golden or expected-output tests. No test needs the network, and no theme's files are committed.
- A commit is a subject line only. Nothing is pushed or merged.

## Review focus

Each has its test:

1. Ctrl-C, a cut connection or a killed run in the middle of a download: nothing under the theme's name, and the next run starts again (Task 1).
2. An archive that leads out of its folder, holds a link, or is an HTML page (Task 1).
3. A list that is a sign-in page, is down, or has lost its shape: a problem, not "the list hasn't got it" (Task 1).
4. Two handhelds in one run, or `apply` right after `plan`: one look at the list, one download, one failure (Tasks 1 and 2).
5. A download of hundreds of MB for a copy that can't be made (Task 2).

## What the pre-flight changed (2027-01-01)

An Opus agent ran the first version on its own clone: the steps did what they say. What is fixed in the diffs below, each with a test:

1. Two runs that downloaded at once could keep a theme with files missing, for good: each run works in a folder of its own, and the first to end keeps its copy. The pre-flight proposed a lock on the
   folder; separate folders need none, on any computer, and neither run fails.
2. `apply` downloaded a theme that went between `plan` and `apply`: it downloads nothing now.
3. The note on a folder in `themes/` that is no theme was lost beside any problem, so the `git clone` line was all one saw where that very folder was in the way.
4. A list whose entries lost their shape read as "the list hasn't got it"; an archive with a file and a folder of one name was blamed on reap's own folder; one with two top folders was merged; and a cache that
   can't be written was found out after the download.

Left: two files that differ only by case become one on a Mac, as on a handheld's shared storage; an address in the list with a port or a slash at its end is refused, and none has one.

## Files

| file | what changes |
|---|---|
| `src/reap/themelist.py` (new) | `ThemeList(http, folder, say)`: `find(app, address, name, describes) -> Listed \| None`, `download(app, listed, describes) -> tuple[Path, str]`; `Listed(name, folder, address)`; `holds(folder, describes) -> bool`, from `settings/theme_copy.py` |
| `src/reap/errors.py`, `src/reap/workspace.py` | `ThemeError`; `Workspace.downloaded_themes: Path` |
| `src/reap/scan/apps/esde.py` | checks that ES-DE's downloader still reads the list by the words `themelist` does |
| `src/reap/settings/theme_copy.py` | `place_for(reads, keys, name, picking) -> str \| None`, taken out of `theme_copy` |
| `src/reap/settings/theme.py` | `theme_wanted(reads, keys, given, themes, lists: ThemeList, picking)` |
| `src/reap/settings/files.py` | `ThemeCopy.fetched: str \| None`; `lines(app) -> list[str]` in place of `line` |
| `src/reap/settings/step.py` | one `ThemeList` for the run |

---

### Task 1: the list, and a theme downloaded from it

**Produces:** the first three rows above.

- [ ] **Step 1: the tests.** Apply:

````diff
diff --git a/tests/test_scan_esde.py b/tests/test_scan_esde.py
index c59c9a5..62a8783 100644
--- a/tests/test_scan_esde.py
+++ b/tests/test_scan_esde.py
@@ -408,6 +408,16 @@ DOWNLOADER_CPP = """\
 
     const std::string repositoryName {"themes-list"};
     const std::string url {"https://gitlab.com/es-de/themes/themes-list.git"};
+
+    const std::string themesFile {mThemeDirectory + "themes-list/themes.json"};
+#if defined(__ANDROID__)
+    const std::vector<std::string> themeKeys {"themes", "themesAndroid"};
+#endif
+                    themeEntry.reponame = theme["reponame"].GetString();
+                    themeEntry.url = theme["url"].GetString();
+
+    const std::string path {mThemeDirectory + repositoryName};
+    errorCode = git_clone(&repository, &url[0], &path[0], &cloneOptions);
 """
 
 LINEAR = """\
@@ -772,6 +782,11 @@ def test_the_themes_folders_adb_can_list_and_what_the_source_says_of_themes():
     (esde.THEME_HEADER, "selectable {false}", "selectable {true}", "what a variant starts as no longer has"),
     (esde.FILE_SYSTEM, "sExternalDataDirectory", "sInternalDataDirectory", "getInternalAppDataDirectory no longer has"),
     (esde.DOWNLOADER, "https://gitlab.com/es-de/themes/themes-list.git", "", "can't find the theme list's address"),
+    (esde.DOWNLOADER, "themes-list/themes.json", "themes-list/list.json", "the downloader no longer has 'const std::string themesFile"),
+    (esde.DOWNLOADER, '"themesAndroid"', '"themesMobile"', "the downloader no longer has '#if defined(__ANDROID__) const std::vector"),
+    (esde.DOWNLOADER, 'theme["url"]', 'theme["address"]', "the downloader no longer has 'themeEntry.url"),
+    (esde.DOWNLOADER, "{mThemeDirectory + repositoryName}", "{mThemeDirectory}", "the downloader no longer has 'const std::string path"),
+    (esde.DOWNLOADER, 'theme["reponame"]', 'theme["folder"]', "the downloader no longer has 'themeEntry.reponame"),
     ("themes/linear-es-de/capabilities.xml", "</themeCapabilities>", "", "capabilities.xml: not well-formed XML"),
 ])
 def test_themes_kept_read_or_found_another_way_are_a_scanner_problem(path, old, new, problem):
diff --git a/tests/test_themelist.py b/tests/test_themelist.py
new file mode 100644
index 0000000..a1c9cd0
--- /dev/null
+++ b/tests/test_themelist.py
@@ -0,0 +1,249 @@
+"""A frontend's own list of themes and a theme downloaded from it, with a stand-in for the network (docs/topics/writing.md#a-theme-from-the-frontends-list)."""
+
+import io
+import json
+import os
+import threading
+import zipfile
+
+import pytest
+
+from reap.appdata import Apps
+from reap.errors import ThemeError
+from reap.net import Http
+from reap.themelist import Listed, ThemeList
+from tests.apkbuild import make_zip
+from tests.fakenet import FakeWeb, Page
+
+ADDRESS = "https://gitlab.com/es-de/themes/themes-list.git"
+LIST = "https://gitlab.com/es-de/themes/themes-list/-/raw/HEAD/themes.json"
+GITHUB = "https://github.com/someone/made-up-es-de/archive/HEAD.zip"
+XML = "capabilities.xml"
+TOP = "made-up-es-de-0123abc"
+FILES = {f"{TOP}/{XML}": b"<themeCapabilities/>", f"{TOP}/art/snes.svg": b"<svg/>", f"{TOP}/.gitignore": b"x"}
+ON_ES_DE = "https://git.es-de.org/themes/modern-es-de.git"
+
+
+def listing(*themes, android=()):
+    def entries(pairs):
+        return [{"name": "A Title", "reponame": name, "url": url, "variants": ["Grid Covers"]} for name, url in pairs]
+
+    return json.dumps({"latestStableRelease": "52", "themes": entries(themes or [("made-up-es-de", "https://github.com/someone/made-up-es-de.git")]),
+                       "themesAndroid": entries(android)})
+
+
+def lists(tmp_path, pages):
+    web, said = FakeWeb(pages), []
+    made = ThemeList(Http("a-token", transport=web), tmp_path / "themes", said.append)
+    made.web, made.said = web, said
+    return made
+
+
+def find(made, name="made-up-es-de"):
+    return made.find("esde", ADDRESS, name, XML)
+
+
+def download(made, name="made-up-es-de"):
+    return made.download("esde", find(made, name), XML, planning=True)
+
+
+def under(folder):
+    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())
+
+
+def test_the_address_in_the_stored_scan_is_of_a_list_reap_can_read(tmp_path):
+    made = lists(tmp_path, {LIST: listing()})
+    assert made.find("esde", Apps().stored("esde").facts.themes.list_, "made-up-es-de", XML) is not None
+
+
+def test_a_theme_is_downloaded_once_and_kept(tmp_path):
+    made = lists(tmp_path, {LIST: listing(), GITHUB: make_zip(FILES)})
+    found = find(made, "Made-Up-ES-DE")
+    assert found == Listed("made-up-es-de", None, "https://github.com/someone/made-up-es-de.git")
+    folder, where = made.download("esde", found, XML, planning=True)
+    assert (folder, where) == (tmp_path / "themes" / "esde" / "made-up-es-de", "github.com/someone/made-up-es-de")
+    assert under(tmp_path / "themes") == [f"esde/made-up-es-de/{name}" for name in (".gitignore", "art/snes.svg", XML)]
+    assert made.said == ["downloading the theme made-up-es-de from github.com, which can take minutes"]
+    assert not any("authorization" in headers for _url, headers in made.web.requests)
+    later = lists(tmp_path, {})  # a later run asks for nothing, the list included
+    assert find(later, "MADE-UP-es-de") == Listed("made-up-es-de", folder)
+
+
+def test_each_part_of_the_list_and_each_host_reap_has_code_for(tmp_path):
+    made = lists(tmp_path, {
+        LIST: listing(android=[("other-es-de", "https://gitlab.com/a/group/other-es-de.git")]),
+        "https://gitlab.com/a/group/other-es-de/-/archive/HEAD/other-es-de-HEAD.zip": make_zip(FILES),
+    })
+    assert download(made, "other-es-de")[1] == "gitlab.com/a/group/other-es-de"
+
+
+def test_a_name_the_list_doesnt_have_is_none_and_the_list_is_asked_once(tmp_path):
+    made = lists(tmp_path, {LIST: listing()})
+    assert find(made, "A Title") is None and find(made, "nowhere") is None  # its titles are for people
+    assert [url for url, _headers in made.web.requests] == [LIST] and not (tmp_path / "themes").exists()
+
+
+@pytest.mark.parametrize("page, why", [
+    (Page(status=503), f"{LIST}: HTTP 503"),
+    (Page(b"<html>sign in</html>"), "the answer is not JSON"),
+    (Page(b'{"themes": {}}'), "it isn't a list of themes"),
+    (Page(b"[]"), "it isn't a list of themes"),
+    (Page(b'{"themes": [{"folder": "made-up-es-de", "url": "https://github.com/someone/made-up-es-de.git"}]}'), "it isn't a list of themes"),
+    (Page(listing().replace('"themesAndroid": []', '"themesAndroid": {}')), "it isn't a list of themes"),
+])
+def test_a_list_that_cant_be_read_says_why_and_is_asked_once(tmp_path, page, why):
+    made = lists(tmp_path, {LIST: page})
+    for name in ("made-up-es-de", "other-es-de"):
+        with pytest.raises(ThemeError) as caught:
+            find(made, name)
+        assert str(caught.value).startswith(f"{name} isn't on the device or in themes/, and esde's theme list, which may have it, can't be read: ")
+        assert why in str(caught.value)
+    assert len(made.web.requests) == 1
+
+
+def test_an_entry_without_a_name_or_an_address_is_passed_over(tmp_path):
+    entries = [None, {"reponame": "made-up-es-de"}, {"reponame": 5, "url": "x"}, {"reponame": "made-up-es-de", "url": "https://github.com/someone/made-up-es-de.git"}]
+    assert find(lists(tmp_path, {LIST: json.dumps({"themes": entries})})).address
+
+
+def linked():
+    entry = zipfile.ZipInfo(f"{TOP}/art/link.svg")
+    entry.external_attr = 0o120777 << 16
+    return entry
+
+
+def zipped(*entries):
+    held = io.BytesIO()
+    with zipfile.ZipFile(held, "w") as bundle:
+        for name, data in (*FILES.items(), *entries):
+            bundle.writestr(name, data)
+    return held.getvalue()
+
+
+def spoiled():
+    """A whole archive but for one byte of a file's text."""
+    return make_zip(FILES).replace(b"<svg/>", b"<sVg/>")
+
+
+@pytest.mark.parametrize("page, why", [
+    (Page(status=404), f"{GITHUB}: HTTP 404"),
+    (Page(status=429), f"{GITHUB}: HTTP 429"),
+    (Page(make_zip(FILES), headers={"Content-Length": "100000"}), "of 100000 bytes"),
+    (Page(make_zip(FILES)[:-40]), "can't be unpacked"),
+    (Page(b"<html>busy</html>"), "can't be unpacked"),
+    (Page(spoiled()), "can't be unpacked"),
+    (Page(make_zip({f"{TOP}/theme/{XML}": b"<themeCapabilities/>"})), f"it has no {XML} at its top, so it is no theme to esde"),
+    (Page(zipped((f"{TOP}/../../../out.txt", b"x"))), "a path that reap won't follow"),
+    (Page(zipped(("/out.txt", b"x"))), "a path that reap won't follow"),
+    (Page(zipped((f"{TOP}/a\\..\\out.txt", b"x"))), "a path that reap won't follow"),
+    (Page(zipped((f"{TOP}/C:out.txt", b"x"))), "a path that reap won't follow"),
+    (Page(zipped(("other/theme.xml", b"x"))), "'other/theme.xml' beside the theme's folder"),
+    (Page(zipped((f"{TOP}/art", b"x"))), "what came has a file and a folder of one name"),
+    (Page(zipped((linked(), b"../other.svg"))), "holds a link, 'made-up-es-de-0123abc/art/link.svg'"),
+    (Page(zipped(("out.txt", b"x"))), "beside the theme's folder"),
+])
+def test_a_download_that_fails_leaves_nothing_and_is_tried_once_in_a_run(tmp_path, page, why):
+    made = lists(tmp_path, {LIST: listing(), GITHUB: page})
+    for _device in range(2):
+        with pytest.raises(ThemeError) as caught:
+            download(made)
+        assert str(caught.value).startswith("made-up-es-de can't be downloaded: ") and why in str(caught.value)
+    assert [url for url, _headers in made.web.requests] == [LIST, GITHUB]
+    assert [path for path in tmp_path.rglob("*") if path.is_file()] == [] and list((tmp_path / "themes").glob("esde.part*")) == []
+    again = lists(tmp_path, {LIST: listing(), GITHUB: make_zip(FILES)})
+    assert download(again)[0].is_dir()
+
+
+def test_what_a_killed_run_left_goes_a_day_later_and_one_still_at_work_is_left(tmp_path):
+    old, busy = tmp_path / "themes" / "esde.part-old", tmp_path / "themes" / "esde.part-busy"
+    for part in (old, busy):
+        (part / "made-up-es-de").mkdir(parents=True)
+        (part / "made-up-es-de" / "left.png").write_bytes(b"x")
+    os.utime(old, (0, 0))
+    folder, _where = download(lists(tmp_path, {LIST: listing(), GITHUB: make_zip(FILES)}))
+    assert "left.png" not in under(folder) and not old.exists() and under(busy) == ["made-up-es-de/left.png"]
+
+
+def test_two_runs_at_once_both_end_with_a_whole_theme(tmp_path):
+    both, got = threading.Barrier(2, timeout=10), []
+
+    class Together(FakeWeb):
+        def __call__(self, request, sink=None):
+            answer = super().__call__(request, sink)
+            if request.full_url == GITHUB:
+                both.wait()  # each has its archive, and neither has unpacked it
+            return answer
+
+    def one():
+        made = ThemeList(Http(transport=Together({LIST: listing(), GITHUB: make_zip(FILES)})), tmp_path / "themes", lambda text: None)
+        got.append(download(made)[0])
+
+    runs = [threading.Thread(target=one) for _ in range(2)]
+    for run in runs:
+        run.start()
+    for run in runs:
+        run.join()
+    assert got == [tmp_path / "themes" / "esde" / "made-up-es-de"] * 2
+    assert under(tmp_path / "themes") == [f"esde/made-up-es-de/{name}" for name in (".gitignore", "art/snes.svg", XML)]
+
+
+def test_only_plan_downloads(tmp_path):
+    made = lists(tmp_path, {LIST: listing()})
+    with pytest.raises(ThemeError, match="isn't now; run plan again"):
+        made.download("esde", find(made), XML, planning=False)
+    assert len(made.web.requests) == 1
+
+
+def test_a_cache_that_cant_be_written_or_read_says_so(tmp_path):
+    (tmp_path / "themes").mkdir()
+    (tmp_path / "themes" / "esde").write_bytes(b"a file")
+    made = lists(tmp_path, {LIST: listing()})
+    with pytest.raises(ThemeError, match="made-up-es-de can't be downloaded: reap's folder for it can't be read or written: "):
+        download(made)  # before it asks for hundreds of MB
+    assert len(made.web.requests) == 1
+
+
+def test_a_download_that_is_stopped_leaves_nothing(tmp_path):
+    made = lists(tmp_path, {LIST: listing()})
+    found, asked = find(made), made.web
+
+    def stopped(request, sink=None):
+        sink.write(b"PK")
+        raise KeyboardInterrupt
+
+    made._http = Http(transport=stopped)
+    with pytest.raises(KeyboardInterrupt):
+        made.download("esde", found, XML, planning=True)
+    assert len(asked.requests) == 1 and under(tmp_path) == []
+
+
+@pytest.mark.parametrize("url, why", [
+    (ON_ES_DE, "it is on git.es-de.org, which reap can't download from. Put its folder in themes/ in your workspace, as this does there:"
+               f" git clone {ON_ES_DE} themes/made-up-es-de"),
+    ("http://github.com/someone/made-up-es-de.git", "isn't the address of a repository that reap can follow"),
+    ("https://github.com/someone/../made-up-es-de", "isn't the address of a repository that reap can follow"),
+    ("https://github.com.example.org/someone/made-up-es-de.git", "it is on github.com.example.org, which reap can't download from"),
+])
+def test_an_address_reap_cant_download_from_is_asked_for_nothing(tmp_path, url, why):
+    made = lists(tmp_path, {LIST: listing(("made-up-es-de", url))})
+    with pytest.raises(ThemeError, match="made-up-es-de can't be downloaded: ") as caught:
+        download(made)
+    assert why in str(caught.value) and len(made.web.requests) == 1 and made.said == []
+
+
+def test_a_list_on_a_host_reap_has_no_code_for(tmp_path):
+    with pytest.raises(ThemeError, match="can't be read: it is on git.es-de.org, which reap can't read one from"):
+        lists(tmp_path, {}).find("esde", "https://git.es-de.org/themes/themes-list.git", "made-up-es-de", XML)
+
+
+def test_a_name_that_is_no_folders_is_refused(tmp_path):
+    made = lists(tmp_path, {LIST: listing(("../made-up", "https://github.com/someone/made-up-es-de.git"))})
+    with pytest.raises(ThemeError, match="its name in the list is no folder's"):
+        download(made, "../made-up")
+
+
+def test_a_kept_folder_that_is_no_theme_any_more_is_said(tmp_path):
+    kept = tmp_path / "themes" / "esde" / "made-up-es-de"
+    kept.mkdir(parents=True)
+    with pytest.raises(ThemeError, match="has no capabilities.xml; remove that folder, and reap downloads it again"):
+        find(lists(tmp_path, {}))
````

- [ ] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_themelist.py tests/test_scan_esde.py`. Expected: fails, `reap.themelist` isn't there.
- [ ] **Step 3: the code.** Apply:

````diff
diff --git a/src/reap/errors.py b/src/reap/errors.py
index 1c8bc47..5a800a3 100644
--- a/src/reap/errors.py
+++ b/src/reap/errors.py
@@ -30,6 +30,10 @@ class CoreError(ReapError):
     """A RetroArch core could not be downloaded, checked or sideloaded."""
 
 
+class ThemeError(ReapError):
+    """A theme of a frontend's own list can't be had, or the list can't."""
+
+
 class LibraryError(ReapError):
     """Your copy tool couldn't be started, or its answer isn't a report reap can go by."""
 
diff --git a/src/reap/scan/apps/esde.py b/src/reap/scan/apps/esde.py
index e3a51c7..f25914b 100644
--- a/src/reap/scan/apps/esde.py
+++ b/src/reap/scan/apps/esde.py
@@ -16,7 +16,8 @@ At the release's commit it reads:
   their emulators' packages;
 - es-core/src/ThemeData.cpp, ThemeData.h and utils/FileSystemUtil.cpp, and es-app/src/guis/GuiThemeDownloader.cpp: the folders it
   looks for themes in and which of them wins, the theme it falls back to, the folder names it passes over, its own
-  transitions, font sizes and aspect ratios, the words it reads in a theme's capabilities.xml, and its theme list's address;
+  transitions, font sizes and aspect ratios, the words it reads in a theme's capabilities.xml, and its theme list's address and
+  the words it reads there;
 - themes/<name>/capabilities.xml: what each theme in its source declares;
 - its seven menus, for each key's name on screen, its choices and the menu it is in (reap.scan.apps.esdemenus), with a sweep of every other source
   file that sets a key.
@@ -121,6 +122,13 @@ _PASSED_OVER = re.compile(
 _ENTRY = re.compile(r'^\s*\{"([^"]+)"(?:, "[^"]*")?\}(?:,|(\};))\s*$')
 _FALLBACK = re.compile(r'theme = sThemes\.find\("([^"]+)"\);')
 _LIST_URL = re.compile(r'const std::string repositoryName \{"themes-list"\}; const std::string url \{"(https://[^"]+)"\};')
+# What the downloader reads of that list and how it names a theme's folder, which reap.themelist goes by too.
+_LIST_READ = (
+    'const std::string themesFile {mThemeDirectory + "themes-list/themes.json"};',
+    '#if defined(__ANDROID__) const std::vector<std::string> themeKeys {"themes", "themesAndroid"};',
+    'themeEntry.reponame = theme["reponame"].GetString();', 'themeEntry.url = theme["url"].GetString();',
+    "const std::string path {mThemeDirectory + repositoryName};", "git_clone(&repository, &url[0], &path[0], &cloneOptions);",
+)
 # What parseThemeCapabilities reads of a theme's file, which reap.appdata's read_capabilities reads too.
 _CAPABILITIES = (
     '"/capabilities.xml"', 'doc.child("themeCapabilities")', 'themeCapabilities.child("aspectRatio")', 'themeCapabilities.child("fontSize")',
@@ -502,6 +510,8 @@ def _themes(tree: Tree, places: dict[str, Place], where: dict[str, str]) -> Them
         where[theme_item(name)] = path
     if fallback not in bundled:
         raise ScanError(f"{THEMES}{fallback}/capabilities.xml isn't in the source, and ES-DE falls back to that theme")
+    for token in _LIST_READ:
+        _holds(downloading, token, DOWNLOADER, "the downloader")
     address = _one(_LIST_URL, downloading, DOWNLOADER, "the theme list's address")[1]
     return Themes(fallback, (passed[1], f"*{passed[3]}"), words, address, bundled)
 
diff --git a/src/reap/themelist.py b/src/reap/themelist.py
new file mode 100644
index 0000000..f55c8e4
--- /dev/null
+++ b/src/reap/themelist.py
@@ -0,0 +1,192 @@
+"""A frontend's own list of themes, and a theme of it downloaded to this computer (docs/topics/writing.md#a-theme-from-the-frontends-list).
+
+The list is the one the frontend's downloader offers: a git repository with one JSON file, whose address is in the frontend's stored scan. It names
+each theme's repository. A theme is taken as its host's own archive of the head of that repository, and kept under `var/cache/themes/`."""
+
+from __future__ import annotations
+
+import os
+import re
+import shutil
+import stat
+import tempfile
+import time
+import zipfile
+from collections.abc import Callable
+from dataclasses import dataclass
+from pathlib import Path, PurePosixPath
+from urllib.parse import quote
+
+from reap.errors import NetError, ThemeError
+from reap.net import Http
+
+# What the frontend's downloader reads of its list; its scanner checks that it still does.
+_LIST_FILE = "themes.json"
+_PARTS = ("themes", "themesAndroid")
+_REPOSITORY = re.compile(r"https://(?P<host>[A-Za-z0-9.-]+)/(?P<path>[\w.-]+(?:/[\w.-]+)+)", re.ASCII)
+_LEFT_BEHIND = 24 * 60 * 60  # seconds after which a folder that a download works in is one that a killed run left
+_FOLDER = re.compile(r"[A-Za-z0-9_-][\w.-]*", re.ASCII)
+
+# By host: a repository's archive at the head of its default branch, and a file of a repository there.
+_ARCHIVES: dict[str, Callable[[str], str]] = {
+    "github.com": lambda path: f"https://github.com/{path}/archive/HEAD.zip",  # its web pages, which its API's hourly limit doesn't count
+    "gitlab.com": lambda path: f"https://gitlab.com/{path}/-/archive/HEAD/{path.rsplit('/', 1)[-1]}-HEAD.zip",
+}
+_LIST_FILES: dict[str, Callable[[str, str], str]] = {
+    "gitlab.com": lambda path, name: f"https://gitlab.com/{path}/-/raw/HEAD/{quote(name)}",
+}
+
+
+@dataclass(frozen=True)
+class Listed:
+    """A theme that is in a frontend's list: its folder's `name`; the `folder` of the copy kept on this computer, or None where there is none yet; and
+    the `address` of its repository, empty for one that is kept."""
+
+    name: str
+    folder: Path | None
+    address: str = ""
+
+
+def _repository(address: str) -> tuple[str, str]:
+    """A repository's host and its path there. ThemeError for an address that is no HTTPS one of a repository."""
+    found = _REPOSITORY.fullmatch(address)
+    path = found["path"].removesuffix(".git") if found is not None else ""
+    if found is None or any(part in ("", ".", "..") for part in path.split("/")):
+        raise ThemeError(f"{address!r} isn't the address of a repository that reap can follow")
+    return found["host"].lower(), path
+
+
+def holds(folder: Path, describes: str) -> bool:
+    """Whether a folder on this computer has the file that says it is a theme, by that very name: a disk that ignores case finds one spelled another
+    way too, and an app on a device may not."""
+    return any(each.name == describes and each.is_file() for each in folder.iterdir())
+
+
+def _unpack(archive: Path, into: Path) -> None:
+    """The files of a repository's archive, without the one folder that holds them all."""
+    tops: set[str] = set()
+    with zipfile.ZipFile(archive) as bundle:
+        for entry in bundle.infolist():
+            path = PurePosixPath(entry.filename)
+            if path.is_absolute() or ".." in path.parts or "\\" in entry.filename or ":" in entry.filename:
+                raise ThemeError(f"its archive has a path that reap won't follow, {entry.filename!r}")
+            if stat.S_ISLNK(entry.external_attr >> 16):
+                raise ThemeError(f"its archive holds a link, {entry.filename!r}, which a device can't")
+            tops.update(path.parts[:1])
+            if len(tops) > 1 or (len(path.parts) < 2 and not entry.is_dir()):
+                raise ThemeError(f"its archive has {entry.filename!r} beside the theme's folder, which no repository's has")
+            target = into.joinpath(*path.parts[1:])
+            if entry.is_dir():
+                target.mkdir(parents=True, exist_ok=True)
+                continue
+            target.parent.mkdir(parents=True, exist_ok=True)
+            with bundle.open(entry) as source, open(target, "wb") as sink:  # read to its end, which checks its CRC
+                shutil.copyfileobj(source, sink)
+
+
+class ThemeList:
+    """One run's look at the lists of its frontends: each is asked for once, and a theme that can't be downloaded is tried once, for all the run's
+    devices. `folder` is where themes are kept, a folder for each frontend, and `say` tells the person what takes a while. Every error is a
+    ThemeError, whose text names the theme and says why."""
+
+    def __init__(self, http: Http, folder: Path, say: Callable[[str], None]):
+        self._http = http
+        self._folder = folder
+        self._say = say
+        self._lists: dict[str, dict[str, Listed] | str] = {}  # by address; the text is why there is none
+        self._failed: dict[tuple[str, str], str] = {}
+
+    def find(self, app: str, address: str, name: str, describes: str) -> Listed | None:
+        """The theme called `name`, in any case: the one kept from an earlier run, with no look at the list; else as the list at `address` has it,
+        or None where it has no such theme. `describes` is the file that says a folder is a theme."""
+        try:
+            folder = self._folder / app
+            kept = next((each for each in sorted(folder.iterdir()) if each.name.casefold() == name.casefold()), None) if folder.is_dir() else None
+            if kept is not None and not holds(kept, describes):
+                raise ThemeError(f"{kept}, where reap keeps the theme it downloaded, has no {describes}; remove that folder, and reap downloads it again")
+        except OSError as exc:
+            raise ThemeError(f"{name} can't be looked for among the themes reap downloaded: {exc}") from exc
+        if kept is not None:
+            return Listed(kept.name, kept)
+        if address not in self._lists:
+            try:
+                self._lists[address] = self._read(address)
+            except (ThemeError, NetError) as exc:
+                self._lists[address] = str(exc)
+        listed = self._lists[address]
+        if isinstance(listed, str):
+            raise ThemeError(f"{name} isn't on the device or in themes/, and {app}'s theme list, which may have it, can't be read: {listed}")
+        return listed.get(name.casefold())
+
+    def _read(self, address: str) -> dict[str, Listed]:
+        """The themes of a list, by name in small letters. An entry with no name or no address is passed over, as the frontend does."""
+        host, path = _repository(address)
+        if host not in _LIST_FILES:
+            raise ThemeError(f"it is on {host}, which reap can't read one from")
+        url = _LIST_FILES[host](path, _LIST_FILE)
+        data = self._http.get_json(url)
+        parts = [data.get(part, []) for part in _PARTS] if isinstance(data, dict) else []
+        got: dict[str, Listed] = {}
+        for entry in (entry for part in parts if isinstance(part, list) for entry in part if isinstance(entry, dict)):
+            name, where = entry.get("reponame"), entry.get("url")
+            if isinstance(name, str) and isinstance(where, str):
+                got.setdefault(name.casefold(), Listed(name, None, where))
+        if not got or not all(isinstance(part, list) for part in parts):
+            raise ThemeError(f"{url}: it isn't a list of themes that reap can follow")
+        return got
+
+    def download(self, app: str, listed: Listed, describes: str, planning: bool) -> tuple[Path, str]:
+        """A theme of the list that isn't kept yet: its folder on this computer, and the repository it came from. Only while `planning`: `apply`
+        copies what `plan` listed."""
+        key = (app, listed.name)
+        if key not in self._failed:
+            if not planning:
+                raise ThemeError(f"{listed.name} was on the device or on this computer when the plan was made, and isn't now; run plan again")
+            try:
+                return self._download(app, listed, describes)
+            except (ThemeError, NetError) as exc:
+                self._failed[key] = f"{listed.name} can't be downloaded: {exc}"
+            except OSError as exc:
+                self._failed[key] = f"{listed.name} can't be downloaded: reap's folder for it can't be read or written: {exc}"
+        raise ThemeError(self._failed[key])
+
+    def _download(self, app: str, listed: Listed, describes: str) -> tuple[Path, str]:
+        name = listed.name
+        host, path = _repository(listed.address)
+        if _FOLDER.fullmatch(name) is None:
+            raise ThemeError("its name in the list is no folder's")
+        if host not in _ARCHIVES:
+            raise ThemeError(f"it is on {host}, which reap can't download from. Put its folder in themes/ in your workspace, as this does there:"
+                             f" git clone {listed.address} themes/{name}")
+        url, folder = _ARCHIVES[host](path), self._folder / app / name
+        folder.parent.mkdir(parents=True, exist_ok=True)
+        for left in self._folder.glob(f"{app}.part-*"):
+            if time.time() - left.stat().st_mtime > _LEFT_BEHIND:
+                shutil.rmtree(left, ignore_errors=True)
+        self._say(f"downloading the theme {name} from {host}, which can take minutes")
+        part = Path(tempfile.mkdtemp(prefix=f"{app}.part-", dir=self._folder))  # this run's own: another may be downloading too
+        try:
+            archive, whole = part / "archive.zip", part / name
+            response = self._http.download(url, archive)
+            expected, came = response.headers.get("content-length", ""), archive.stat().st_size
+            if expected.isdigit() and came != int(expected):  # urllib gives a body cut short as a 200 (reap.buildbot.fetch)
+                raise ThemeError(f"{url}: download stopped after {came} of {expected} bytes")
+            whole.mkdir()
+            try:
+                _unpack(archive, whole)
+            except (FileExistsError, IsADirectoryError, NotADirectoryError) as exc:
+                raise ThemeError(f"{url}: what came has a file and a folder of one name ({exc})") from exc
+            except (ThemeError, OSError):
+                raise
+            except Exception as exc:  # what zipfile raises on a bad archive is an open set
+                raise ThemeError(f"{url}: what came can't be unpacked ({exc})") from exc
+            if not holds(whole, describes):
+                raise ThemeError(f"it has no {describes} at its top, so it is no theme to {app}")
+            try:
+                os.rename(whole, folder)
+            except OSError:
+                if not folder.is_dir() or not holds(folder, describes):
+                    raise  # else another run was first, and its copy is as good
+        finally:
+            shutil.rmtree(part, ignore_errors=True)
+        return folder, f"{host}/{path}"
diff --git a/src/reap/workspace.py b/src/reap/workspace.py
index 4d9e3d4..cb6c383 100644
--- a/src/reap/workspace.py
+++ b/src/reap/workspace.py
@@ -33,6 +33,11 @@ class Workspace:
     def cache(self) -> Path:
         return self.var / "cache"
 
+    @property
+    def downloaded_themes(self) -> Path:
+        """The themes reap downloaded from a frontend's own list, a folder for each frontend (reap.themelist)."""
+        return self.cache / "themes"
+
     def device_dir(self, serial: str) -> Path:
         return self.var / "devices" / serial
 
````

- [ ] **Step 4:** the same command passes, and so does `tests/test_architecture.py`.
- [ ] **Step 5:** commit, `ES-DE's theme, fetched: its theme list, and a theme downloaded from it`.

### Task 2: the settings step asks the list

**Consumes:** `ThemeList`, `Listed`, `holds`, `ThemeError`, `Workspace.downloaded_themes`.

- [ ] **Step 1: the tests.** Apply:

````diff
diff --git a/tests/test_settings_theme.py b/tests/test_settings_theme.py
index 0f7c352..043f227 100644
--- a/tests/test_settings_theme.py
+++ b/tests/test_settings_theme.py
@@ -3,8 +3,10 @@
 import pytest
 
 from reap.errors import DeviceError
+from reap.net import Http
 from reap.run import Outcome
 from reap.settings.step import SettingsStep
+from tests.fakenet import FakeWeb
 from tests.test_settings_formats import ES
 from tests.test_settings_step import (
     ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, key_of, nova_device, planned, set_lines,
@@ -14,6 +16,8 @@ DOWNLOADED = f"{STORAGE}/Android/data/{ESDE}/files/themes"
 BY_HAND = f"{STORAGE}/ES-DE/themes"
 GET = "theme: Main menu > UI Settings > Theme downloader: download made-up-es-de"
 WAITS = "esde: its theme's settings wait for made-up-es-de to be on the device"
+LIST = "https://gitlab.com/es-de/themes/themes-list/-/raw/HEAD/themes.json"  # as the stored scan's address comes to
+WITHOUT_IT = '{"themes": [{"name": "Other", "reponame": "other-es-de", "url": "https://github.com/someone/other-es-de.git"}]}'
 MADE_UP = b"""<!-- a made-up theme -->
 <themeCapabilities>
     <aspectRatio>16:9</aspectRatio>
@@ -40,9 +44,11 @@ def opened():
     return dev
 
 
-def themed(tmp_path, dev, theme, outcome="unchanged", step=None):
+def themed(tmp_path, dev, theme, outcome="unchanged", step=None, web=None):
+    """`web` answers for the network; without it ES-DE's theme list is there and hasn't got the theme."""
     b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))], step=step,
               config=f"apps: {{obtainium: {{install: false}}, esde: {{theme: {theme}}}}}\n")
+    b.run.ctx.http = Http(transport=web if web is not None else FakeWeb({LIST: WITHOUT_IT}))
     b.plan = b.step.plan(b.run, b.earlier)
     return b
 
diff --git a/tests/test_settings_theme_fetch.py b/tests/test_settings_theme_fetch.py
new file mode 100644
index 0000000..05b5fbd
--- /dev/null
+++ b/tests/test_settings_theme_fetch.py
@@ -0,0 +1,133 @@
+"""A theme from ES-DE's own list, downloaded in `plan` and copied in `apply`, on a simulated device (docs/topics/writing.md#a-theme-from-the-frontends-list)."""
+
+import pytest
+
+from reap.run import Outcome
+from tests.apkbuild import make_zip
+from tests.fakenet import FakeWeb, Page
+from tests.test_settings_formats import ES
+from tests.test_settings_step import ES_SETTINGS, STORAGE
+from tests.test_settings_theme import BY_HAND, DOWNLOADED, GET, LIST, MADE_UP, WAITS, changes, opened, themed  # noqa: F401
+from tests.test_settings_theme_copy import COPIED, FILES, LINE, NAME, put, under
+from tests.test_themelist import GITHUB, ON_ES_DE, listing
+
+FETCH = f"  {'fetch theme':<16} {'esde':<14} {NAME} from esde's theme list (github.com/someone/{NAME}), downloaded to this computer"
+WROTE = Outcome(True, "esde: wrote 2 keys in es_settings.xml")
+
+
+def web(page=None, **more):
+    return FakeWeb({LIST: listing(**more), GITHUB: page or make_zip({f"{NAME}-0123abc/{name}": data for name, data in FILES.items()})})
+
+
+def test_a_theme_by_name_alone_is_fetched_copied_and_chosen_and_a_second_plan_is_quiet(tmp_path, opened):
+    theme, net = f"{{name: {NAME}, variant: list}}", web()
+    b = themed(tmp_path, opened, theme, web=net)
+    assert b.plan.lines[:2] == [FETCH, LINE] and set(changes(b.plan)) == {"Theme", "ThemeVariant"}
+    assert b.plan.problems == b.plan.notes == b.plan.asked == [] and b.plan.changes and not b.plan.waiting and not opened.pushed
+    assert "downloading the theme" in b.run.ctx.err.getvalue()
+    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, WROTE]
+    assert under(opened, BY_HAND) == {f"{NAME}/{name}": data for name, data in FILES.items()}
+    assert b.run.state.data["themes"]["esde"]["copied"][NAME]["from"] == f"var/cache/themes/esde/{NAME}"
+    assert [url for url, _headers in net.requests] == [LIST, GITHUB]
+    again = themed(tmp_path, opened, theme, web=FakeWeb({})).plan
+    assert again.lines == [] and not again.changes
+
+
+def test_one_downloaded_before_is_copied_with_nothing_asked_of_the_network(tmp_path, opened):
+    themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
+    b = themed(tmp_path, opened, f"{{name: Made-Up-ES-DE, variant: list}}", web=FakeWeb({}))
+    assert b.plan.lines[0] == LINE and FETCH not in b.plan.lines
+    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, WROTE]
+
+
+def test_its_choices_are_checked_against_the_theme_and_not_the_list(tmp_path, opened):
+    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: Grid Covers, color_scheme: dark}}", web=web())
+    assert b.plan.problems == [f"esde: {NAME} has no variant 'Grid Covers'; it has: grid, list"]
+    assert LINE in b.plan.lines and set(changes(b.plan)) == {"Theme", "ThemeColorScheme"}
+
+
+@pytest.mark.parametrize("where", ["device", "themes/", "ships"])
+def test_the_list_isnt_asked_for_a_theme_that_is_nearer(tmp_path, opened, where):
+    if where == "device":
+        opened.remote_files[f"{DOWNLOADED}/{NAME}/capabilities.xml"] = MADE_UP
+    elif where == "themes/":
+        put(tmp_path / "themes" / NAME, FILES)
+        put(tmp_path / "var" / "cache" / "themes" / "esde" / NAME, {"capabilities.xml": b"<other/>"})
+    b = themed(tmp_path, opened, f"{{name: {'linear-es-de' if where == 'ships' else NAME}}}", web=FakeWeb({}))
+    assert b.plan.problems == [] and (LINE in b.plan.lines) is (where == "themes/")
+
+
+def test_a_folder_of_yours_that_is_no_theme_is_said_and_the_list_is_asked(tmp_path, opened):
+    put(tmp_path / "themes" / NAME, {"theme.xml": b"<theme/>"})
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
+    assert b.plan.lines[:2] == [FETCH, LINE]
+    assert b.plan.notes == [f"esde: {tmp_path / 'themes' / NAME} has no capabilities.xml at its top, so it isn't copied: it is no theme to esde"]
+
+
+def test_a_folder_of_yours_that_is_no_theme_is_said_beside_what_else_is_wrong(tmp_path, opened):
+    put(tmp_path / "themes" / NAME, {f"{NAME}/capabilities.xml": MADE_UP})  # a folder too deep
+    said = f"esde: {tmp_path / 'themes' / NAME} has no capabilities.xml at its top, so it isn't copied: it is no theme to esde"
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=FakeWeb({LIST: listing((NAME, ON_ES_DE))}))
+    assert len(b.plan.problems) == 1 and b.plan.notes == [said]
+    opened.free = 0
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
+    assert "not copied" in b.plan.problems[0] and b.plan.notes == [said]
+
+
+def test_apply_downloads_nothing_the_plan_didnt(tmp_path, opened):
+    there, net = f"{DOWNLOADED}/{NAME}/capabilities.xml", web()
+    opened.remote_files[there] = MADE_UP
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net)
+    del opened.remote_files[there]
+    assert b.step.apply(b.run, b.plan, b.earlier) == [
+        Outcome(False, f"esde: {NAME} was on the device or on this computer when the plan was made, and isn't now; run plan again")]
+    assert GITHUB not in [url for url, _headers in net.requests] and opened.remote_files[ES_SETTINGS] == ES
+
+
+@pytest.mark.parametrize("net, problem", [
+    (FakeWeb({LIST: Page(status=503)}), f"{NAME} isn't on the device or in themes/, and esde's theme list, which may have it, can't be read: {LIST}: HTTP 503"),
+    (web(Page(status=404)), f"{NAME} can't be downloaded: {GITHUB}: HTTP 404"),
+    (FakeWeb({LIST: listing((NAME, ON_ES_DE))}), f"{NAME} can't be downloaded: it is on git.es-de.org, which reap can't download from. Put its folder"
+     f" in themes/ in your workspace, as this does there: git clone {ON_ES_DE} themes/{NAME}"),
+])
+def test_one_that_cant_be_had_is_a_problem_and_the_rest_of_the_file_is_written(tmp_path, opened, net, problem):
+    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}, settings: {{controls: {{layout: nintendo}}}}", web=net)
+    assert b.plan.problems == [f"esde: {problem}"] and b.plan.failed and b.plan.asked == [] and list(changes(b.plan)) == ["InputSwapButtons"]
+    asked = len(net.requests)
+    assert b.step.apply(b.run, b.plan, b.earlier) == [
+        Outcome(False, f"esde: {problem}"), Outcome(True, "esde: wrote 1 key in es_settings.xml")]
+    assert len(net.requests) == asked and not [*(tmp_path / "var").glob("cache/themes/*/*")]
+
+
+def test_a_name_the_list_hasnt_got_is_yours_to_get(tmp_path, opened):
+    b = themed(tmp_path, opened, "{name: nowhere-es-de}", web=web())
+    assert [each.text for each in b.plan.asked] == [GET.replace(NAME, "nowhere-es-de")] and b.plan.problems == []
+
+
+def test_nothing_is_downloaded_for_a_copy_that_cant_be_made(tmp_path, opened):
+    opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"] = b"yours"
+    net = web()
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net)
+    assert len(b.plan.problems) == 1 and b.plan.problems[0].startswith(f"esde: {NAME} isn't copied: {BY_HAND}/{NAME} is there and has no capabilities.xml")
+    del opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"]
+    opened.remote_files[f"{STORAGE}/Emulators/ES-DE/themes/{NAME}/capabilities.xml"] = MADE_UP  # where it is to be picked
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}, data_folder: Emulators/ES-DE", web=net)
+    assert b.plan.problems == [] and WAITS in b.plan.notes and not any("theme" in line for line in b.plan.lines)
+    assert GITHUB not in [url for url, _headers in net.requests]
+
+
+def test_before_es_de_was_opened_it_is_fetched_and_the_copy_waits(tmp_path, opened):
+    del opened.remote_files[ES_SETTINGS]
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=web())
+    assert b.plan.lines[0] == FETCH and "once you have opened esde" in b.plan.lines[1]
+    assert all(each.pending for each in b.step.apply(b.run, b.plan, b.earlier)) and not opened.pushed
+    opened.remote_files[ES_SETTINGS] = ES
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=FakeWeb({}))
+    assert b.step.apply(b.run, b.plan, b.earlier)[0] == COPIED
+
+
+def test_two_handhelds_in_one_run_take_one_download(tmp_path, opened):
+    net = web()
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}", web=net)
+    second = b.step.plan(b.run, b.earlier)
+    assert second.lines[0] == LINE and [url for url, _headers in net.requests] == [LIST, GITHUB]
````

- [ ] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_settings_theme_fetch.py`. Expected: fails.
- [ ] **Step 3: the code.** Apply:

````diff
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 4398b5d..4396dc1 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -129,15 +129,17 @@ class Copies:
 
 @dataclass(frozen=True)
 class ThemeCopy:
-    """A theme of yours to copy to the device (writing.md#a-theme-copied-from-your-computer): `name`, its folder's, which is `source` on the
+    """A theme on this computer to copy to the device (writing.md#a-theme-copied-from-your-computer): `name`, its folder's, which is `source` on the
     computer and goes into `folder`, the app's for themes. `files` holds each file's path under `source` with its size, the one that says
-    it is a theme last. `waits` is what has to come before the copy, in words; None when nothing has to."""
+    it is a theme last. `waits` is what has to come before the copy, in words; None when nothing has to. `fetched` is the repository this run
+    downloaded it from (writing.md#a-theme-from-the-frontends-list); None for one that was here already."""
 
     name: str
     source: Path
     folder: str
     files: dict[str, int]
     waits: str | None = None
+    fetched: str | None = None
 
     @property
     def target(self) -> str:
@@ -147,11 +149,14 @@ class ThemeCopy:
     def size(self) -> str:
         return size(sum(self.files.values()))
 
-    def line(self, app: str) -> str:
+    def lines(self, app: str) -> list[str]:
         """What `plan` prints of it."""
         count = f"{len(self.files):,} file{'' if len(self.files) == 1 else 's'}"
         waits = f"; {self.waits}" if self.waits is not None else ""
-        return f"  {'copy theme':<16} {app:<14} {self.name} -> {self.folder}   ({self.size}, {count}{waits})"
+        copied = f"  {'copy theme':<16} {app:<14} {self.name} -> {self.folder}   ({self.size}, {count}{waits})"
+        if self.fetched is None:
+            return [copied]
+        return [f"  {'fetch theme':<16} {app:<14} {self.name} from {app}'s theme list ({self.fetched}), downloaded to this computer", copied]
 
 
 @dataclass
@@ -178,7 +183,7 @@ class AppWork:
     them. `in_effect` maps each options file's path to the options in effect for it, each with whether you typed it for that file, and `right`
     holds the paths of those that need nothing written: all is as the config wants. `arriving` holds the system files your library is
     about to bring, which count as there, and those that are late, which don't. `left` are the copies a stopped run left beside the app's files.
-    `theme` is a theme of yours to copy to the device before its keys are written."""
+    `theme` is a theme on this computer to copy to the device before its keys are written."""
 
     key: str
     package: str
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index e1b8c4b..339ac5e 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -53,6 +53,7 @@ from reap.settings.system_files import _count_files, _loose_notes, _system_files
 from reap.settings.theme import only_planned, theme_wanted, without_theme
 from reap.settings.theme_copy import copy_theme, left_themes
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for, your_folder
+from reap.themelist import ThemeList
 
 sleep = time.sleep  # every wait; tests replace it
 CLOSE_WAIT = 3  # seconds between the Home key and the force-stop: the app saves as it goes to the background
@@ -262,7 +263,7 @@ def _options(values: dict[str, str]) -> str:
 
 
 def _lines(work: AppWork, moving: bool) -> list[str]:
-    lines = [work.theme.line(work.key)] if work.theme is not None else []
+    lines = work.theme.lines(work.key) if work.theme is not None else []
     for file in work.files:
         lines += file.lines(work.key)
     for folder in work.moves:
@@ -358,6 +359,7 @@ class SettingsStep:
         self._settings = settings
         self._move_files = move_files
         self._secrets = secrets  # None: the workspace's own, from the first look-up on
+        self._theme_lists: ThemeList | None = None  # made for the first app whose theme is looked for
 
     def _look_up(self, run: DeviceRun, value: str) -> str:
         """A secret's value, looked up once for all the devices of a run, in `plan` and in `apply`."""
@@ -365,6 +367,13 @@ class SettingsStep:
             self._secrets = Secrets(run.ctx.workspace.secrets_path)
         return self._secrets.look_up(value)
 
+    def _themes(self, run: DeviceRun) -> ThemeList:
+        """The frontends' own lists of themes, asked for once for all the devices of a run, in `plan` and in `apply`."""
+        if self._theme_lists is None:
+            ctx = run.ctx
+            self._theme_lists = ThemeList(ctx.http, ctx.workspace.downloaded_themes, lambda text: print(text, file=ctx.err, flush=True))
+        return self._theme_lists
+
     def _left(self, run: DeviceRun, works: list[AppWork]) -> Leftovers:
         """What earlier runs left that holds a secret, this device's: in the originals of every app reap has facts of, wanted or not."""
         workspace, serial = run.ctx.workspace, run.facts.serial
@@ -521,7 +530,7 @@ class SettingsStep:
             if mapping.theme is not None and given and not any(within(stored.facts, mapping.theme.file, place) for place in pending):
                 # in a pending place its file waits for a pick, which a note says, and so does a theme in there
                 picking = work.moving.get(data_place(stored.facts))
-                theme = theme_wanted(reads, mapping.theme, given, run.ctx.workspace.themes_dir, picking)
+                theme = theme_wanted(reads, mapping.theme, given, run.ctx.workspace.themes_dir, self._themes(run), picking, planning=predicted)
                 wanted += theme.items
                 work.theme = theme.copy
                 work.notes += [item.text for item in theme.items if isinstance(item, Note)]
diff --git a/src/reap/settings/theme.py b/src/reap/settings/theme.py
index c7e5319..9235fd8 100644
--- a/src/reap/settings/theme.py
+++ b/src/reap/settings/theme.py
@@ -1,5 +1,6 @@
 """The theme a frontend is to use, `apps.<app>.theme` (docs/topics/writing.md#a-frontends-theme), for the settings step: found in the
-folders the app keeps themes in, or in your workspace, from where it is copied (reap.settings.theme_copy); its choices checked against what it
+folders the app keeps themes in, or in your workspace, or in the app's own list of themes (reap.themelist), from where it is copied
+(reap.settings.theme_copy); its choices checked against what it
 declares; and its keys written only once it is there, since a frontend replaces the name of a theme it can't find. Which keys, folders and
 file is the mapping's `theme` block's to say."""
 
@@ -10,10 +11,11 @@ from pathlib import Path
 
 from reap.appdata import THEME_CHOICES, Theme, ThemeKeys, UnreadableTheme, read_capabilities
 from reap.device.staged import STAGED
-from reap.errors import DeviceError
+from reap.errors import DeviceError, ThemeError
 from reap.settings.files import FileWork, Reads, ThemeCopy, _listing
-from reap.settings.theme_copy import CantCopy, holds, on_computer, theme_copy
+from reap.settings.theme_copy import CantCopy, on_computer, place_for, theme_copy
 from reap.settings.wanted import Instruction, KeyChange, Note
+from reap.themelist import ThemeList, holds
 
 _LABEL = "theme."  # what a change to one of the theme's keys is labelled with, before the config's word for it
 
@@ -29,7 +31,7 @@ class _Found:
 @dataclass
 class ThemeWanted:
     """What comes of `apps.<app>.theme` on this device: the keys to write, or what is yours to do and a note; what is wrong; and the theme to
-    copy first, when it is on your computer and not on the device."""
+    copy first, when it is on this computer and not on the device."""
 
     items: list[KeyChange | Instruction | Note]
     problems: list[str]
@@ -78,27 +80,41 @@ def _no_such(app: str, found: _Found, choice: str, value: str, takes: tuple[str,
     return f"{app}: {found.name} has no {what} '{value}'; {listed}"
 
 
-def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str], themes: Path, picking: str | None) -> ThemeWanted:
-    """`given` is the config's `apps.<app>.theme`, checked by its form as it loaded; `themes` the folder you keep themes in; `picking` the
-    folder that is still to be picked as the app's data folder, if any."""
+def theme_wanted(
+    reads: Reads, keys: ThemeKeys, given: dict[str, str], themes: Path, lists: ThemeList, picking: str | None, planning: bool,
+) -> ThemeWanted:
+    """`given` is the config's `apps.<app>.theme`, checked by its form as it loaded; `themes` the folder you keep themes in; `lists` the
+    frontends' own lists of themes; `picking` the folder that is still to be picked as the app's data folder, if any; and `planning` is False in `apply`, which downloads nothing."""
     app, line = reads.app, f"apps.{reads.app}.theme"
     if "name" not in given:
         return ThemeWanted([], [])
-    name, yours, source = given["name"], [], None
+    name, source, fetched, no_theme = given["name"], None, None, []
+    waiting = Note(f"{app}: its theme's settings wait for {name} to be on the device")
     try:
         found = _find(reads, keys, name)
         if found is None:
             yours = on_computer(themes, name)
             source = next((folder for folder in yours if holds(folder, keys.describes)), None)
+            if source is None:
+                no_theme = [Note(f"{app}: {folder} has no {keys.describes} at its top, so it isn't copied: it is no theme to {app}") for folder in yours]
+            listed = lists.find(app, reads.facts.themes.list_, name, keys.describes) if source is None else None
+            if listed is not None:
+                source = listed.folder
+                if source is None:  # a download can be hundreds of MB, so only for a copy that can be made
+                    if place_for(reads, keys, listed.name, picking) is None:
+                        return ThemeWanted([waiting, *no_theme], [])
+                    source, fetched = lists.download(app, listed, keys.describes, planning)
             if source is not None:
                 path = source / keys.describes
                 found = _Found(source.name, _declared(reads, str(path), path.read_bytes()))
+    except ThemeError as exc:
+        return ThemeWanted([*no_theme], [f"{app}: {exc}"])
+    except CantCopy as exc:
+        return ThemeWanted([*no_theme], [f"{app}: {name} {exc}"])
     except (DeviceError, UnreadableTheme, OSError) as exc:
-        return ThemeWanted([], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"])
-    waiting = Note(f"{app}: its theme's settings wait for {name} to be on the device")
+        return ThemeWanted([*no_theme], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"])
     if found is None:
         get = Instruction("theme", f"theme: {keys.by_hand}: download {name}", repeats=True)
-        no_theme = [Note(f"{app}: {folder} has no {keys.describes} at its top, so it isn't copied: it is no theme to {app}") for folder in yours]
         return ThemeWanted([get, waiting, *no_theme], [])
     wanted = ThemeWanted([KeyChange(keys.file, keys.name, found.name, f"{_LABEL}name", why=line)], [])
     for choice in [choice for choice in THEME_CHOICES if choice in given]:
@@ -111,10 +127,13 @@ def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str], themes: P
         return wanted
     try:
         wanted.copy = theme_copy(reads, keys, source, picking)
+        if wanted.copy is not None:
+            wanted.copy = replace(wanted.copy, fetched=fetched)
     except (CantCopy, DeviceError, OSError) as exc:
-        return ThemeWanted([], [f"{app}: {source.name} {exc}" if isinstance(exc, CantCopy) else f"{app}: {source.name} can't be copied: {exc}"])
+        return ThemeWanted([*no_theme], [f"{app}: {source.name} {exc}" if isinstance(exc, CantCopy) else f"{app}: {source.name} can't be copied: {exc}"])
     if picking is not None and reads.document(keys.file) is not None:
         wanted.items = [waiting]  # the file there is the one in the folder the app is to leave
+    wanted.items += no_theme
     return wanted
 
 
diff --git a/src/reap/settings/theme_copy.py b/src/reap/settings/theme_copy.py
index 011a850..8c9a2db 100644
--- a/src/reap/settings/theme_copy.py
+++ b/src/reap/settings/theme_copy.py
@@ -1,4 +1,4 @@
-"""A frontend's theme copied from your workspace (docs/topics/writing.md#a-theme-copied-from-your-computer), for the settings step: in `plan`, the
+"""A frontend's theme copied from your computer (docs/topics/writing.md#a-theme-copied-from-your-computer), for the settings step: in `plan`, the
 theme on your computer and what stands in the way of a copy or comes before it; in `apply`, the copy, made beside its place and given its name once
 it is whole, so the app never sees half of one."""
 
@@ -35,12 +35,6 @@ def on_computer(themes: Path, name: str) -> list[Path]:
     return sorted(each for each in themes.iterdir() if each.name.casefold() == name.casefold() and each.is_dir())
 
 
-def holds(folder: Path, describes: str) -> bool:
-    """Whether a folder of yours has the file that says it is a theme, by that very name: a disk that ignores case finds one spelled another
-    way too, and an app on a device may not."""
-    return any(each.name == describes and each.is_file() for each in folder.iterdir())
-
-
 def _refuse(exc: OSError) -> None:
     raise exc
 
@@ -70,22 +64,31 @@ def free_on(dev: DeviceLike, path: str) -> int:
     return int(found[1]) * 1024
 
 
-def theme_copy(reads: Reads, keys: ThemeKeys, source: Path, picking: str | None) -> ThemeCopy | None:
-    """The copy of the theme at `source`, which the app hasn't got. None where it is in the folder you are to pick already, and where the app's
-    folder for themes is nowhere reap can see, as its settings file then is, of which the step says so. CantCopy when something else is in its
-    place, when it doesn't fit, or for a link in it."""
+def place_for(reads: Reads, keys: ThemeKeys, name: str, picking: str | None) -> str | None:
+    """The folder the theme called `name`, which the app hasn't got, is to go into. None where it is in the folder you are to pick already, and where the
+    app's folder for themes is nowhere reap can see, as its settings file then is, of which the step says so. CantCopy when something else is in its
+    place."""
     folder = reads.located(keys.copy_to).path
     if folder is None:
         return None
     if picking is not None:  # the app keeps its themes in the folder you are to pick, once you have
         folder = picking + folder.removeprefix(reads.located(data_place(reads.facts)).path)
     if reads.exists(folder):
-        there = next((each for each in _listing(reads.dev, folder) if each.casefold() == source.name.casefold()), None)
+        there = next((each for each in _listing(reads.dev, folder) if each.casefold() == name.casefold()), None)
         if there is not None:
             if reads.exists(f"{folder}/{there}/{keys.describes}"):
                 return None
             raise CantCopy(f"isn't copied: {folder}/{there} is there and has no {keys.describes}, so it is no theme to {reads.app}, and reap"
                            " replaces none; remove it, then run plan again")
+    return folder
+
+
+def theme_copy(reads: Reads, keys: ThemeKeys, source: Path, picking: str | None) -> ThemeCopy | None:
+    """The copy of the theme at `source`, which the app hasn't got, or None where it has no place for it (`place_for`). CantCopy also when it
+    doesn't fit, or for a link in it."""
+    folder = place_for(reads, keys, source.name, picking)
+    if folder is None:
+        return None
     files = _files(source, keys.describes)
     need, free = sum(files.values()), free_on(reads.dev, folder)
     if picking is None:
````

- [ ] **Step 4:** the whole suite on both Pythons: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`. Expected: 4276 passed, 1 skipped on each.
- [ ] **Step 5:** commit, `ES-DE's theme, fetched: reap downloads a theme by its name`.
