# ARMSX2 Scanner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Every subagent runs on Opus.

**Goal:** `reap plan` lists what ARMSX2 needs: its six hotkeys and its button layout by hand, the ROM folder to pick, and where its memory cards, save states and BIOS go; and `reap-scan` checks those facts against each release.

**Architecture:** A new scanner, `reap.scan.apps.armsx2`, reads 13 named files of ARMSX2's source with fixed patterns, and runs the existing sweep with ARMSX2's own accessor as a mark. Two shared changes come first: a scanner is told its release's name, and it fetches only the files it names, because ARMSX2's source is 408 MB. No code in `reap.settings` changes: the settings step already handles an app whose settings are all by hand.

**Tech Stack:** Python 3.11+ (the standard library), `git`, pytest, `uv`.

**Spec:** `plans/2026-12-22-armsx2-scanner-design.md`, approved by the user on 2026-12-22 ("Approve as recommended"), from `tasks/2026-12-22-armsx2-research.md`.

## Global Constraints

- Stored-scan `format` stays `5` and the mapping schema stays as it is. If either has to change, stop and report.
- Read `CLAUDE.md`, `docs/spec.md` and `docs/architecture.md` first. Docs change before code, and `docs/` holds current facts only.
- Run both suites before calling a task done: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`. They can run at the same time.
- A commit message is one subject line: no body, no trailers. Commit on this branch only. No merge, push, rebase or device command.
- Shared docs: edit only what the tasks name. The Status and count sentences, and the other sentences this work wants, are in `tasks/2026-12-22-armsx2-research.md` for the orchestrator.
- The hakuX thread owns `android.Layout`'s defaults and `code_keys`. Pass every `Layout` field; add no default.
- Never print or store a value of ARMSX2's sign-in data (`achievements.ini`, `discord.token`, `ra.webApiKey`). The scanner reads source only.
- Each implementer writes its task file, `tasks/2026-12-22-armsx2-scanner-task-<N>-<slug>.md`, and adds it to its commit by name.

## Before Task 1

The branch must hold `main` with the refactor split merged (`3e8fb73` or later): this plan's diffs are against `main` at `77bbbd1`. The merge into this branch is the user's to approve. Check with `git merge-base --is-ancestor 3e8fb73 HEAD`, then take both suites' baseline: 1209 passed, 1 skipped at `77bbbd1`. Counts below assume it; a later `main` adds its own tests to each.

If a diff doesn't apply because `main` has moved, make the same change by hand; each is small and named.

## Review Focus

1. A cache another version of reap filled with whole commits: nothing is fetched again. Pinned by `test_fetch_files_brings_only_the_files_named_and_once` (nothing missing, no fetch).
2. A repository with submodules, as melonDS's: the listing names them, and they aren't files. Pinned by `test_fetch_files_passes_over_a_submodule`.
3. A release that writes a hotkey in another shape: a scanner problem naming the line, never a hotkey silently dropped. Pinned by `test_a_changed_hotkey_or_bind_list_is_a_scanner_problem`.
4. A release that stops pushing settings into the INI at a game start, or moves the push elsewhere: a scanner problem, since the INI may be writable again. Pinned by `test_a_fact_that_moved_is_a_scanner_problem`.
5. A by-hand line naming a hotkey ARMSX2 has renamed: the scan's report shows the label as Changed, `accept` still stores it, and the test suite then fails until the line is updated. Pinned by `test_the_stored_scan_holds_what_the_mapping_names`.

## Files

| file | change | task |
|---|---|---|
| `src/reap/scan/tree.py` | `Tree.release`, `Tree.fetch`; listing fetches nothing | 1 |
| `src/reap/scan/gitcache.py` | `fetch_files` takes paths, and fetches only those | 1 |
| `src/reap/scan/cli.py` | passes the release's name to the tree | 1 |
| `src/reap/scan/apps/android.py` | `sweep` fetches the files it is about to read | 1 |
| `src/reap/scan/apps/melondsfamily.py` | names the commit's files to `fetch`, where it listed them for the side effect | 1 |
| `src/reap/scan/apps/armsx2.py` | new: the scanner | 2 |
| `src/reap/scan/apps/__init__.py` | registers it | 2 |
| `src/reap/data/apps/armsx2.scan.json`, `armsx2.yaml` | new: the stored scan (generated) and the mapping | 3 |
| `docs/topics/scanning.md`, `docs/architecture.md`, `docs/topics/devices.md` | the fetch and the marks; ARMSX2's rows; checks 19 to 24 | 1, 3 |

---

### Task 1: A scanner knows its release and fetches only what it reads

**Files:**
- Modify: `docs/topics/scanning.md`, `docs/architecture.md`
- Modify: `src/reap/scan/tree.py`, `src/reap/scan/gitcache.py`, `src/reap/scan/cli.py`, `src/reap/scan/apps/android.py` (`sweep`), `src/reap/scan/apps/melondsfamily.py` (`scan`)
- Test: `tests/test_scan_tree.py`, `tests/test_scan_git.py`, `tests/test_scan_cli.py`, `tests/test_scan_android.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `Tree.release: str | None`; `Tree.fetch(paths: Iterable[str]) -> None`, which does nothing unless the tree is git-backed;
  - `DictTree(files, release=None)`; `GitTree(cache, url, commit, release=None)` (the `ref` parameter is gone);
  - `GitCache.fetch_files(url, commit, paths)` (it was `(url, ref, commit)`).

- [ ] **Step 1: Docs.** Apply:

```diff
diff --git c/docs/topics/scanning.md i/docs/topics/scanning.md
index d9cdf65..3ad74c0 100644
--- c/docs/topics/scanning.md
+++ i/docs/topics/scanning.md
@@ -482,10 +482,10 @@ For each app:
    - A commit is fetched shallow (`--depth 1`) and without file contents (`--filter=blob:none`),
      which brings the directory trees and nothing else.
-   - Only the files a scanner reads are downloaded, each when it's first read; a scanner that sweeps the tree
-     ([Keeping up with releases](#keeping-up-with-releases)) fetches the commit's files in one go instead (a few
-     megabytes).
-   - Nothing is checked out, and a commit already in the cache isn't fetched again, except that a scanner that
-     sweeps fetches its files once. If that fetch leaves a file missing, the scan stops with an error rather than
-     download each file on its own.
+   - Only the files a scanner reads are downloaded. Each comes when it's first read, unless the scanner names it to
+     `tree.fetch` before that: a scanner that reads many files, and the sweep
+     ([Keeping up with releases](#keeping-up-with-releases)), fetch theirs in one go. Listing a commit's paths
+     downloads no file.
+   - Nothing is checked out, and neither a commit nor a file already in the cache is fetched again. If a one-go
+     fetch leaves a file missing, the scan stops with an error rather than download each file on its own.
    - The commit is the one the release rule found. If its tag or branch has moved on since, the fetch
      fails rather than scan a different commit.
@@ -786,8 +786,7 @@ accepted core's stored facts and any change to its `Spec`.
 
 `reap-scan` needs `git` (`reap` itself doesn't), 2.45 or later, and, for `models`, `adb`. It reads tags,
-branches and files with `git`; only an app whose release rule is the pack's pick (WatermelonDS) reaches the
+branches and files with `git`; only an app whose release rule is the pack's pick (WatermelonDS, ARMSX2) reaches the
 GitHub API, through the same client and token as `reap pack`. Below 2.45, `git --no-lazy-fetch`, which finds a commit
-already in the cache, fails, so the commit is fetched again on every run. Below 2.36, `git fetch --refetch`,
-which fetches a sweep's files in one go, fails too, and a scan that sweeps stops with `git`'s error.
+already in the cache, fails, so the commit is fetched again on every run.
 
 ## Keeping up with releases
@@ -818,5 +817,7 @@ not duplicated. `reap-scan models` isn't part of the run: it needs a device.
 
 **The sweep.** An Android app keeps its settings in SharedPreferences, and a file that names the type, an
-accessor named for it or the opener call holds the text `sharedpreferences` (any case), which marks it. A
+accessor named for it or the opener call holds the text `sharedpreferences` (any case), which marks it. An app
+that shares one accessor under another name adds that as a mark: most of ARMSX2's files that touch its preferences
+name only `MainActivityRuntime.prefs`. A
 scanner for such an app lists the source sets its flavor and build type include and the rest, and reads every
 Kotlin and Java file in the built sets of every module the build includes. A marked file the scanner neither
@@ -829,6 +830,6 @@ reads one module per `include(":module")` call), no `include` call, an `includeB
 included module with no source set, or a source set the scanner names neither as built nor as unbuilt. An
 `unread` entry names one file, never a pattern, so a release's new file is always a problem and never slides
-under a glob. The files of the release are fetched in one go for the sweep (a few megabytes) instead of one
-lazy download each. A mechanism with no mark in source can't be swept; the scanner's `beyond` says so.
+under a glob. The files the sweep reads (the built sets' source files it doesn't already know) are fetched in one go
+for it, and no others, since an app's repository can hold hundreds of megabytes: ARMSX2's is 408 MB. A mechanism with no mark in source can't be swept; the scanner's `beyond` says so.
 
 **What that buys and what it doesn't.** A release that adds a preference-using class costs one file
diff --git c/docs/architecture.md i/docs/architecture.md
index e0103c1..d9f48df 100644
--- c/docs/architecture.md
+++ i/docs/architecture.md
@@ -93,5 +93,5 @@ pack release ──────fetch──────────────
 | `access.py` | `Access` (an app's storage model, whether it's granted, and what it can read and write by path on each volume); `storage_model`, Android's rules; `predict`, from an APK and the planned grants; `read`, from the device (`dumpsys package`, `appops get`); `op_allowed`, an app op's state, which the grants step also reads | [install.md](topics/install.md#storage-access), [install.md](topics/install.md#by-volume) |
 | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, and a branch's head (`branch`); release rules: the highest tag of a pattern, a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, the paths read), `DictTree` for tests, `GitTree` over the cache, which fetches a commit's files in one go on the first `paths` | [scanning.md](topics/scanning.md#the-app-scan) |
+| `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`), registered in `SCANNERS`; `cpp` holds source-reading helpers: `find`, which `esde`, `ppsspp`, `android` and `melondsfamily` use, and the C++ readers `esde` and `ppsspp` use; `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
 | `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report | [scanning.md](topics/scanning.md#the-app-scan) |
@@ -188,5 +188,5 @@ Rules:
 | the maintainer CLI | `reap.scan.cli.main(argv, out=…, err=…, cache=…, scanners=…, data=…, adb=…, ask=…, clock=…, specs=…)` | called directly in `tests/test_scan_cli.py`, with a fake cache (`FakeCache`), a fake scanner, a temporary `data/`, for `cores` a cache of branch heads (`BranchCache`) and made-up `Spec`s, for `folders` a made-up layout, and for `models` a `FakeAdb`, scripted answers and a fixed date |
 | the model probe | `probe(dev, ask, …)`; `reap.scan.models.sleep` between reads while the pad comes back | `tests/test_scan_models.py`: a `FakeDevice` scripted as a Nova whose pad re-enumerates after each change, and answers scripted by prompt; `sleep` replaced with `monkeypatch` |
-| git | `GitCache(root, run=…)` | `tests/test_scan_git.py`: a made-up local repository, fetched by `file://` URL, its branch heads listed, and runners that count fetches, move a tag mid-fetch, swallow the one-go refetch so its files never arrive, or fail as a missing `git` does |
+| git | `GitCache(root, run=…)` | `tests/test_scan_git.py`: a made-up local repository, fetched by `file://` URL, its branch heads listed, and runners that count fetches, move a tag mid-fetch, swallow the one-go fetch so its files never arrive, or fail as a missing `git` does |
 | app source | each scanner's `scan(tree)` | `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py`, `tests/test_scan_melonds.py` and `tests/test_scan_watermelonds.py`: a `DictTree` over a made-up source tree; melonDS's tree lives in `tests/melonds_tree.py`, and WatermelonDS's tests overlay it with the fork's files |
 | core source | `reap.scan.cores.library_name(tree, spec)` | `tests/test_scan_cores.py`: a `DictTree` per shape of `retro_get_system_info` (a literal, a same-file `#define`, a macro in another file, a build define, a call) and a made-up `Spec` for each |
```

- [ ] **Step 2: The failing tests.** Apply:

```diff
diff --git c/tests/test_scan_android.py i/tests/test_scan_android.py
index 665864d..093d20e 100644
--- c/tests/test_scan_android.py
+++ i/tests/test_scan_android.py
@@ -528,4 +528,17 @@ def test_a_marked_file_the_spec_neither_parses_nor_lists_is_a_scanner_problem():
 
 
+def test_the_sweep_fetches_only_the_files_it_reads():
+    fetched = []
+
+    class Recording(DictTree):
+        def fetch(self, paths):
+            fetched.append(sorted(paths))
+
+    listed = PKG + "other/Listed.kt"
+    files = {melondsfamily.SETTINGS: SETTINGS_KTS, REPO: REPO_KT, COMMON: "object Util\n", PLAIN: PLAIN_KT, listed: OTHER_KT, DEBUG: OTHER_KT, "app/src/main/res/values/strings.xml": "<resources/>"}
+    melondsfamily.sweep(Recording(files), spec((CodeFile(REPO),), unread=(Unread(listed, "a test double"),), **SETS), {REPO}, set())
+    assert fetched == [[PLAIN, COMMON]]  # not the parsed file, the listed one, an unbuilt set's or a resource
+
+
 def test_the_marker_matches_an_accessor_in_any_case():
     files = {OTHER: OTHER_KT.replace("sharedPreferences()", "SHAREDPREFERENCES()")}
diff --git c/tests/test_scan_cli.py i/tests/test_scan_cli.py
index 5845bd6..00061b8 100644
--- c/tests/test_scan_cli.py
+++ i/tests/test_scan_cli.py
@@ -62,5 +62,5 @@ class FakeCache:
         return sorted(path for path in self.releases[commit.removesuffix("-commit")] if path.startswith(prefix))
 
-    def fetch_files(self, url, ref, commit):
+    def fetch_files(self, url, commit, paths):
         pass
 
@@ -94,4 +94,18 @@ def test_accept_stores_the_scan_and_reviewed(tmp_path):
 
 
+def test_a_scanner_is_told_the_release_it_reads(tmp_path):
+    told = []
+
+    def scan(tree):
+        told.append(tree.release)
+        return scan_settings_txt(tree)
+
+    scanner = types.SimpleNamespace(SOURCE=URL, newest=FAKE.newest, scan=scan)
+    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app", scanner=scanner)
+    run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan", "app", scanner=scanner)
+    run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan", "app", "--reviewed", scanner=scanner)
+    assert told == ["v1", "v2", "v1"]
+
+
 def test_scan_after_accept_reports_no_change(tmp_path):
     run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
diff --git c/tests/test_scan_git.py i/tests/test_scan_git.py
index 21b5ae1..239b04a 100644
--- c/tests/test_scan_git.py
+++ i/tests/test_scan_git.py
@@ -77,5 +77,5 @@ def test_reading_a_source_that_was_never_fetched_is_a_scan_error(tmp_path, upstr
         GitCache(tmp_path / "cache").read(upstream.as_uri(), _git(upstream, "rev-parse", "v1.10.0"), "a.txt")
     with pytest.raises(ScanError, match="hasn't been fetched"):
-        GitCache(tmp_path / "cache").fetch_files(upstream.as_uri(), "refs/tags/v1.10.0", _git(upstream, "rev-parse", "v1.10.0"))
+        GitCache(tmp_path / "cache").fetch_files(upstream.as_uri(), _git(upstream, "rev-parse", "v1.10.0"), ["a.txt"])
 
 
@@ -150,11 +150,11 @@ def test_paths_lists_the_files_under_a_prefix_at_a_commit(tmp_path, upstream):
 
 
-def test_fetch_files_brings_the_missing_blobs_once(tmp_path, upstream):
+def test_fetch_files_brings_only_the_files_named_and_once(tmp_path, upstream):
     url = upstream.as_uri()
     fetches = []
 
     def run(args, **kwargs):
-        if args[1:3] == ["fetch", "--quiet"]:
-            fetches.append(args)
+        if "fetch" in args:
+            fetches.append((args, kwargs.get("input")))
         return subprocess.run(args, **kwargs)
 
@@ -163,15 +163,36 @@ def test_fetch_files_brings_the_missing_blobs_once(tmp_path, upstream):
     cache.fetch(url, "refs/tags/v1.10.0", commit)
     repo = cache.repo_dir(url)
-    assert _git(repo, "rev-list", "--objects", "--missing=print", commit).count("?") == 2  # a.txt and dir/b.txt
-    cache.fetch_files(url, "refs/tags/v1.10.0", commit)
-    assert "?" not in _git(repo, "rev-list", "--objects", "--missing=print", commit)
-    assert len(fetches) == 2 and "--refetch" in fetches[1]
-    cache.fetch_files(url, "refs/tags/v1.10.0", commit)
+    a, b = (_git(upstream, "rev-parse", f"v1.10.0:{path}") for path in ("a.txt", "dir/b.txt"))
+
+    def missing():
+        listed = _git(repo, "rev-list", "--objects", "--missing=print", commit)
+        return {line[1:] for line in listed.splitlines() if line.startswith("?")}
+
+    assert missing() == {a, b}
+    cache.fetch_files(url, commit, ["dir/b.txt", "dir", "no/such.txt"])  # a folder and an unknown path are ignored
+    assert missing() == {a} and len(fetches) == 2 and fetches[1][1] == f"{b}\n"
+    cache.fetch_files(url, commit, ["dir/b.txt"])
+    cache.fetch_files(url, commit, [])
     assert len(fetches) == 2  # nothing missing: no fetch
+    cache.fetch_files(url, commit, ["a.txt", "dir/b.txt"])
+    assert missing() == set() and fetches[2][1] == f"{a}\n"
+    assert cache.read(url, commit, "a.txt") == "two\n"
+
+
+def test_fetch_files_passes_over_a_submodule(tmp_path, upstream):
+    _git(upstream, "update-index", "--add", "--cacheinfo", f"160000,{_git(upstream, 'rev-parse', 'v1.10.0')},vendored")
+    _git(upstream, "commit", "--quiet", "-m", "a submodule")
+    _git(upstream, "tag", "v1.11.0")
+    url, commit = upstream.as_uri(), _git(upstream, "rev-parse", "v1.11.0")
+    cache = GitCache(tmp_path / "cache")
+    cache.fetch(url, "refs/tags/v1.11.0", commit)
+    cache.fetch_files(url, commit, cache.paths(url, commit))  # paths lists it, as melonDS's submodules are
+    assert cache.paths(url, commit) == ["a.txt", "dir/b.txt", "vendored"]
+    assert cache.read(url, commit, "vendored") is None and cache.read(url, commit, "a.txt") == "two\n"
 
 
 def test_fetch_files_that_bring_nothing_is_a_scan_error(tmp_path, upstream):
     def run(args, **kwargs):
-        if args[1:3] == ["fetch", "--quiet"] and "--refetch" in args:
+        if "--stdin" in args:
             return subprocess.CompletedProcess(args, 0, "", "")
         return subprocess.run(args, **kwargs)
@@ -182,5 +203,5 @@ def test_fetch_files_that_bring_nothing_is_a_scan_error(tmp_path, upstream):
     cache.fetch(url, "refs/tags/v1.10.0", commit)
     with pytest.raises(ScanError, match=re.escape(f"{url}: the files of {commit[:7]} didn't arrive")):
-        cache.fetch_files(url, "refs/tags/v1.10.0", commit)
+        cache.fetch_files(url, commit, ["a.txt"])
 
 
diff --git c/tests/test_scan_tree.py i/tests/test_scan_tree.py
index 652f096..5f1fc52 100644
--- c/tests/test_scan_tree.py
+++ i/tests/test_scan_tree.py
@@ -18,11 +18,20 @@ def test_a_dict_tree_reads_lists_and_remembers():
 
 
+def test_a_tree_knows_its_release_when_told():
+    assert DictTree(FILES, "3.0.5").release == "3.0.5" and DictTree(FILES).release is None
+    assert GitTree(CountingCache(), URL, "abc", "v1").release == "v1" and GitTree(CountingCache(), URL, "abc").release is None
+    DictTree(FILES).fetch(["app/src/main/A.kt"])  # a tree whose files are here has nothing to fetch
+
+
+URL = "https://example.invalid/app.git"
+
+
 class CountingCache:
     def __init__(self):
-        self.fetches = 0
+        self.fetched = []
         self.reads = []
 
-    def fetch_files(self, url, ref, commit):
-        self.fetches += 1
+    def fetch_files(self, url, commit, paths):
+        self.fetched.append((url, commit, list(paths)))
 
     def paths(self, url, commit, prefix=""):
@@ -34,15 +43,16 @@ class CountingCache:
 
 
-def test_a_git_tree_fetches_the_files_on_its_first_listing_only():
+def test_a_git_tree_fetches_the_files_it_is_told_and_listing_fetches_none():
     cache = CountingCache()
-    tree = GitTree(cache, "https://example.invalid/app.git", "refs/tags/v1", "abc")
-    assert tree.read("app/src/main/A.kt") == "class A" and cache.fetches == 0
-    assert tree.paths("common/") == ["common/src/main/C.kt"] and cache.fetches == 1
-    assert tree.paths() == sorted(FILES) and cache.fetches == 1
+    tree = GitTree(cache, URL, "abc")
+    assert tree.paths("common/") == ["common/src/main/C.kt"] and tree.paths() == sorted(FILES) and cache.fetched == []
+    tree.fetch(["app/src/main/A.kt", "common/src/main/C.kt"])
+    assert cache.fetched == [(URL, "abc", ["app/src/main/A.kt", "common/src/main/C.kt"])]
+    assert tree.reads == set()
 
 
 def test_a_git_tree_reads_each_file_once_and_names_a_missing_one():
     cache = CountingCache()
-    tree = GitTree(cache, "https://example.invalid/app.git", "refs/tags/v1", "abc")
+    tree = GitTree(cache, URL, "abc")
     assert tree.read("app/src/main/B.java") == tree.read("app/src/main/B.java")
     assert cache.reads == ["app/src/main/B.java"]
```

- [ ] **Step 3: See them fail.** `uv run pytest -q tests/test_scan_tree.py tests/test_scan_git.py tests/test_scan_cli.py tests/test_scan_android.py`. Expected: failures naming `release`, `fetch` and `fetch_files`' arguments.

- [ ] **Step 4: The code.** `fetch.negotiationAlgorithm=noop` is needed: without it git refuses ids it doesn't already have ("bad revision"), as tried on ARMSX2 and melonDS. Apply:

```diff
diff --git c/src/reap/scan/apps/android.py i/src/reap/scan/apps/android.py
index c1cbf7a..f39ff04 100644
--- c/src/reap/scan/apps/android.py
+++ i/src/reap/scan/apps/android.py
@@ -642,9 +642,10 @@ def sweep(tree: Tree, spec: Spec, parsed: set[str], opened: set[str], *, layout:
     unlisted: list[tuple[str, int, str]] = []  # (path, its first marked line, the marker there)
     getters: list[tuple[str, int]] = []  # (path, the line of its first getter or setter)
-    for path in paths:
-        if not (path.startswith(folders) and path.endswith(_SOURCE)) or path in parsed:
-            continue
-        if path in listed and path not in opened:
-            continue
+    unknown = [
+        path for path in paths
+        if path.startswith(folders) and path.endswith(_SOURCE) and path not in parsed and (path not in listed or path in opened)
+    ]
+    tree.fetch(unknown)  # only what the loop reads, in one go: an app's repository can hold hundreds of megabytes
+    for path in unknown:
         lines = tree.read(path).splitlines()
         marked = next(((number, marker) for number, line in enumerate(lines, 1) for marker in spec.markers if marker in line.lower()), None)
diff --git c/src/reap/scan/apps/melondsfamily.py i/src/reap/scan/apps/melondsfamily.py
index 6ba062a..4df9187 100644
--- c/src/reap/scan/apps/melondsfamily.py
+++ i/src/reap/scan/apps/melondsfamily.py
@@ -133,5 +133,5 @@ class Spec(android.Spec):
 def scan(spec: Spec, tree: Tree) -> Scan:
     if spec.markers:
-        tree.paths()  # a scanner that sweeps fetches the commit's files in one go, before its first read
+        tree.fetch(tree.paths())  # the whole commit in one go, before its first read: a few megabytes
     read = tree.read
     where: dict[str, str] = {}
diff --git c/src/reap/scan/cli.py i/src/reap/scan/cli.py
index a0a8744..f1cda82 100644
--- c/src/reap/scan/cli.py
+++ i/src/reap/scan/cli.py
@@ -134,5 +134,5 @@ def _run_scanner(name: str, scanner: Any, cache: Any, release: Release, commit:
     scanner no longer finds them, so both are reported as scanner problems, never as every key gone."""
     try:
-        scan = scanner.scan(GitTree(cache, scanner.SOURCE, release.ref, commit))
+        scan = scanner.scan(GitTree(cache, scanner.SOURCE, commit, release.name))
     except ValueError as exc:
         raise ScanError(f"{name}'s scanner built a value outside the schema: {exc}") from exc
@@ -227,6 +227,6 @@ def _spec(specs: dict[str, cores.Spec], core: str) -> cores.Spec:
 
 
-def _read_core(spec: cores.Spec, cache: Any, release: Release, commit: str) -> tuple[str, str]:
-    return cores.library_name(GitTree(cache, spec.repository, release.ref, commit), spec)
+def _read_core(spec: cores.Spec, cache: Any, commit: str) -> tuple[str, str]:
+    return cores.library_name(GitTree(cache, spec.repository, commit), spec)
 
 
@@ -246,5 +246,5 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, core
             continue
         try:
-            name, where = _read_core(spec, cache, release, commit)
+            name, where = _read_core(spec, cache, commit)
         except ScanError as exc:
             report = cores.CoreReport(core, release.name, commit, stored.source.commit if stored else None)
@@ -268,5 +268,5 @@ def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, cores_dir:
     release = cores.newest(cache, spec)
     commit = cache.fetch(spec.repository, release.ref, release.commit)
-    name, _where = _read_core(spec, cache, release, commit)
+    name, _where = _read_core(spec, cache, commit)
     appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name))
     print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}", file=out)
diff --git c/src/reap/scan/gitcache.py i/src/reap/scan/gitcache.py
index c46daad..fe16f48 100644
--- c/src/reap/scan/gitcache.py
+++ i/src/reap/scan/gitcache.py
@@ -2,6 +2,6 @@
 
 A commit is fetched shallow and without file contents. Git keeps the source as a promisor remote, so the
-first read of a file downloads that one file and nothing else; a scanner that sweeps fetches the commit's files
-in one go instead.
+first read of a file downloads that one file and nothing else; a scanner that reads many names them first, and they
+are fetched in one go.
 """
 
@@ -10,5 +10,5 @@ from __future__ import annotations
 import subprocess
 from pathlib import Path
-from typing import Callable
+from typing import Callable, Iterable
 from urllib.parse import urlparse
 
@@ -23,8 +23,8 @@ class GitCache:
         self._run = run
 
-    def _git(self, *args: str, cwd: Path | None = None) -> str:
+    def _git(self, *args: str, cwd: Path | None = None, stdin: str | None = None) -> str:
         try:
             proc = self._run(
-                ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
+                ["git", *args], cwd=cwd, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
             )
         except FileNotFoundError as exc:
@@ -107,21 +107,32 @@ class GitCache:
         return sorted(name for name in listed.split("\0") if name and name.startswith(prefix))
 
-    def fetch_files(self, url: str, ref: str, commit: str) -> None:
-        """The files of `commit`, fetched in one go for a scanner that reads hundreds of them. Nothing is
-        fetched when no file is missing. Git 2.36 or later (`--refetch`). `--no-filter` because the first,
-        blob-less fetch stored `blob:none` as the remote's filter, and `--refetch` would inherit it and fetch
-        no files. A file still missing afterwards (a fetch that brought none, or `ref` moved to another commit)
-        is a ScanError, not a silent fall back to one download per read."""
+    def fetch_files(self, url: str, commit: str, paths: Iterable[str]) -> None:
+        """The files at `paths` in `commit`, fetched in one go for a scanner that reads many of them, and no other
+        file of the commit. A path the commit lacks is ignored (reading it says so), and nothing is fetched when no
+        file is missing. The files are asked for by their object ids, on git's standard input, since hundreds of ids
+        are too long for a command line. A file still missing afterwards is a ScanError, not a silent fall back to
+        one download per read."""
         repo = self.repo_dir(url)
         if not (repo / "HEAD").exists():
             raise ScanError(f"{url} hasn't been fetched, so there's nothing to list")
-        if not self._missing(repo, commit):
+        wanted = set(paths)
+        ids = set()
+        for entry in self._git("ls-tree", "-r", "-z", commit, cwd=repo).split("\0"):
+            meta, _, name = entry.partition("\t")
+            if name in wanted and meta.split()[1] == "blob":
+                ids.add(meta.split()[2])
+        missing = ids & self._missing(repo, commit)
+        if not missing:
             return
-        self._git("fetch", "--quiet", "--refetch", "--no-filter", "--depth", "1", "--no-tags", url, f"+{ref}:{ref}", cwd=repo)
-        if self._missing(repo, commit):
+        # The way git itself asks a promisor remote for missing files: without noop it refuses ids it doesn't have.
+        self._git(
+            "-c", "fetch.negotiationAlgorithm=noop", "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin", url,
+            cwd=repo, stdin="".join(f"{blob}\n" for blob in sorted(missing)),
+        )
+        if missing & self._missing(repo, commit):
             raise ScanError(f"{url}: the files of {commit[:7]} didn't arrive")
 
-    def _missing(self, repo: Path, commit: str) -> bool:
-        """Whether any object of `commit` is missing from the cache, as a blob-less fetch leaves its files."""
+    def _missing(self, repo: Path, commit: str) -> set[str]:
+        """The ids of the objects of `commit` that aren't in the cache, as a blob-less fetch leaves its files."""
         listed = self._git("rev-list", "--objects", "--missing=print", commit, cwd=repo)
-        return any(line.startswith("?") for line in listed.splitlines())
+        return {line[1:] for line in listed.splitlines() if line.startswith("?")}
diff --git c/src/reap/scan/tree.py i/src/reap/scan/tree.py
index bf87773..0886bff 100644
--- c/src/reap/scan/tree.py
+++ i/src/reap/scan/tree.py
@@ -1,9 +1,9 @@
 """What a scanner reads from: a file by path, the paths under a prefix, and the record of what it read
-(docs/topics/scanning.md#the-app-scan). The git-backed tree fetches a commit's files in one go the first time a
-scanner lists paths, because a sweep reads hundreds of files and the blob-less cache downloads one per read."""
+(docs/topics/scanning.md#the-app-scan). A scanner that reads many files names them to `fetch` first, because the
+blob-less cache otherwise downloads one per read."""
 
 from __future__ import annotations
 
-from collections.abc import Mapping
+from collections.abc import Iterable, Mapping
 from typing import Any
 
@@ -12,7 +12,9 @@ from reap.errors import ScanError
 
 class Tree:
-    """A Tree is callable so the readers, which take a `read` function, accept it."""
+    """A Tree is callable so the readers, which take a `read` function, accept it. `release` is the name of the release
+    it holds, for an app whose source doesn't name its version; None where the source has no release (a core's)."""
 
-    def __init__(self) -> None:
+    def __init__(self, release: str | None = None) -> None:
+        self.release = release
         self.reads: set[str] = set()
 
@@ -23,4 +25,7 @@ class Tree:
         raise NotImplementedError
 
+    def fetch(self, paths: Iterable[str]) -> None:
+        """Fetch these files in one go, before they're read. Nothing to do where they're already here."""
+
     def __call__(self, path: str) -> str:
         return self.read(path)
@@ -30,6 +35,6 @@ class DictTree(Tree):
     """A made-up tree for tests: a mapping of path to text."""
 
-    def __init__(self, files: Mapping[str, str]) -> None:
-        super().__init__()
+    def __init__(self, files: Mapping[str, str], release: str | None = None) -> None:
+        super().__init__(release)
         self._files = dict(files)
 
@@ -45,12 +50,10 @@ class DictTree(Tree):
 
 class GitTree(Tree):
-    """A commit of a source repository in the git cache. Each file is read once; the first `paths` fetches
-    the commit's files in one go."""
+    """A commit of a source repository in the git cache. Each file is read once. Listing the paths fetches no file."""
 
-    def __init__(self, cache: Any, url: str, ref: str, commit: str) -> None:
-        super().__init__()
-        self._cache, self._url, self._ref, self._commit = cache, url, ref, commit
+    def __init__(self, cache: Any, url: str, commit: str, release: str | None = None) -> None:
+        super().__init__(release)
+        self._cache, self._url, self._commit = cache, url, commit
         self._texts: dict[str, str] = {}
-        self._fetched = False
 
     def read(self, path: str) -> str:
@@ -64,6 +67,6 @@ class GitTree(Tree):
 
     def paths(self, prefix: str = "") -> list[str]:
-        if not self._fetched:
-            self._cache.fetch_files(self._url, self._ref, self._commit)
-            self._fetched = True
         return self._cache.paths(self._url, self._commit, prefix)
+
+    def fetch(self, paths: Iterable[str]) -> None:
+        self._cache.fetch_files(self._url, self._commit, paths)
```

- [ ] **Step 5: Both suites.** Expected: 1213 passed, 1 skipped on each Python.

- [ ] **Step 6: melonDS and WatermelonDS still reproduce, from empty caches (network).** Run each with a fresh workspace, so nothing is cached:

```bash
uv run reap-scan --workspace "$(mktemp -d)" apps scan melonds --reviewed
```

```bash
uv run reap-scan --workspace "$(mktemp -d)" apps scan watermelonds --reviewed
```

Expected: `melonds 2.0.1: reproduces the stored scan` and `watermelonds 0.8.0.rc3: reproduces the stored scan`, each in under a minute. A newer reviewed release on `main` shows its own name.

- [ ] **Step 7: Commit.** `reap-scan: a scanner knows its release and fetches only the files it reads`

---

### Task 2: ARMSX2's scanner

**Files:**
- Create: `src/reap/scan/apps/armsx2.py`
- Modify: `src/reap/scan/apps/__init__.py`
- Test: `tests/test_scan_armsx2.py`

**Interfaces:**
- Consumes: Task 1's `Tree.release`, `Tree.fetch` and `DictTree(files, release)`; `android.sweep(tree, spec, parsed, opened, layout=…)`; `release.pack_release`; `cpp.find`; `KEYCODES` in `reap.scan.models`.
- Produces: `armsx2.SOURCE`, `newest(cache, http=None, pack_dir=None) -> Release`, `scan(tree) -> Scan`, `SPEC`, `BEYOND`, `FILES`.

- [ ] **Step 1: The failing test.** Create `tests/test_scan_armsx2.py`:

```python
"""ARMSX2's scanner on a made-up tree in the shape of its source at 3.0.5."""

import json

import pytest

from reap.appdata import Alternative, Build, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import armsx2
from reap.scan.apps.armsx2 import CARDS, CONFIG, CORE, GRADLE, LAYOUT, MAPPINGS, NATIVE, PKG, PREFS, RELEASE_APK, RELEASE_TARGETS, RUNTIME, SETUP, SETUP_MODEL, SPEC, STATES, WORKFLOW
from reap.scan.tree import DictTree
from tests.fakenet import FakeWeb

MAPPINGS_KT = '''package com.armsx2.input

object ControllerMappings {
    val actions = listOf(
        Action("dpad_up", "D-Pad Up", KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_UP),
        Action("cross", "Cross", KeyEvent.KEYCODE_BUTTON_A, KeyEvent.KEYCODE_BUTTON_A),
        // The DualShock2 Analog button.
        Action("analog", "Analog (toggle)", 200, KeyEvent.KEYCODE_UNKNOWN),
    )

    private const val KEY_PREFIX = "pad.map."
    fun physicalFor(action: Action, player: Int = 0): Int =
        resolveInt(playerPrefix(player) + KEY_PREFIX + action.id, action.defaultPhysicalKeyCode)

    enum class SysHotkey(val prefKey: String, val label: String) {
        MENU("pad.menu.keycode", "Menu / Pause"),

        // Bindable screenshot.
        FAST_FORWARD_TOGGLE("pad.fastforwardtoggle.keycode", "Fast Forward (toggle)"),
        SAVE_SLOT_0("pad.saveslot0.keycode", "Save State To Slot 0"),  // slot 0
    }

    private const val MOD_SUFFIX = ".mod"
    private fun build() { put(physical, action.targetKeyCode) }
    fun hotkeyCode(h: SysHotkey): Int =
        MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)
    fun hotkeyModCode(h: SysHotkey): Int =
        MainActivityRuntime.prefs.getInt(h.prefKey + MOD_SUFFIX, KeyEvent.KEYCODE_UNKNOWN)
}
'''
RUNTIME_KT = '''package com.armsx2.runtime

        fun internalBiosDir(context: Context): File =
            File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")
        private fun internalDataRoot(context: Context): String =
            context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath
        private fun resolveDataRoot(context: Context): String {
            val chosen = systemDirPosix() ?: return internalDataRoot(context)
            return chosen
        }
        private fun applyRendererPrefs() {
            resolved.applyTo()
        }
        prefs = applicationContext.getSharedPreferences("ARMSX2", MODE_PRIVATE)
        systemDir.value = prefs.getString("systemDir", null)
        bios.value = prefs.getString("bios", null)
            val newJson = prefs.getString("romsDirs", null)
'''
SETUP_KT = '''    val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        uri?.let(viewModel::addGameFolder)
    }
    val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        uri?.let { u ->
            runCatching {
                context.contentResolver.takePersistableUriPermission(u, FLAGS)
            }
            com.armsx2.runtime.MainActivityRuntime.resolveTreeUriToPosix(u.toString())
                ?.let(viewModel::selectCustomStorage)
        }
    }
'''
MODEL_KT = '''    fun addGameFolder(uri: Uri) {
        runCatching {
            context.contentResolver.takePersistableUriPermission(uri, FLAGS)
        }
        MainActivityRuntime.setRomsDirs(updated)
    }
                if (!MainActivityRuntime.prefs.edit().putString("systemDir", selected).commit()) {
'''
FILES = {
    LAYOUT.settings: 'rootProject.name = "ARMSX2"\ninclude(":app")\n',
    MAPPINGS: MAPPINGS_KT,
    RUNTIME: RUNTIME_KT,
    CONFIG: '''    private fun put(section: String, key: String, type: String, value: String) {
        else NativeApp.setSetting(section, key, type, value)
    }
''',
    SETUP: SETUP_KT,
    SETUP_MODEL: MODEL_KT,
    CARDS: '    private fun cardDirectory(): File = File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")\n',
    STATES: '            .flatMap { base -> listOf("sstates", "savestates").map { File(base, it) } }\n',
    NATIVE: '''        Path::Combine(EmuFolders::DataRoot, "PCSX2-Android.ini");
Java_kr_co_iefriends_pcsx2_NativeApp_setSetting(JNIEnv *env, jclass clazz,
                                                 jstring p_section) {
        Host::SetBaseStringSettingValue(section.c_str(), key.c_str(), value.c_str());
}
''',
    CORE: '''	Savestates = LoadPathFromSettings(si, DataRoot, "Savestates", "sstates");
	MemoryCards = LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards");
''',
    GRADLE: '''val armsx2ApplicationId = providers.gradleProperty("armsx2.applicationId").orElse("com.armsx2")
        targetSdk = 37
        create("github") {
''',
    RELEASE_APK: '"$GRADLE" -p "$ROOT_DIR" :app:assembleGithubRelease \\\n\t-Parmsx2.versionName="$VN" \\\n',
    RELEASE_TARGETS: '\t\tVC="$VC" VN="$VN" "$HERE/build-release-apk.sh" "$out"\n',
    WORKFLOW: '      VN: ${{ inputs.version }}\n            gh api "repos/x/git/refs" -f ref="refs/tags/$VN" -f sha="$GITHUB_SHA"\n          tools/build-release-targets.sh "${{ matrix.target }}"\n',
}


PUSH = "the push of the settings into the INI at a game start no longer has"


def scanned(release="3.0.5", **changed):
    return armsx2.scan(DictTree({**FILES, **changed.get("files", {})}, release))


def edited(path, old, new):
    assert FILES[path].count(old) == 1
    return {"files": {path: FILES[path].replace(old, new)}}


def test_the_hotkeys_and_binds_are_keys_of_the_private_file():
    scan = scanned()
    keys = {key.key[0]: key for key in scan.facts.keys}
    assert set(keys) == {
        "pad.menu.keycode", "pad.menu.keycode.mod", "pad.fastforwardtoggle.keycode", "pad.fastforwardtoggle.keycode.mod",
        "pad.saveslot0.keycode", "pad.saveslot0.keycode.mod", "pad.map.dpad_up", "pad.map.cross", "pad.map.analog", "systemDir", "bios", "romsDirs",
    }
    assert keys["pad.menu.keycode.mod"] == Key(PREFS, ("pad.menu.keycode.mod",), "button", default="0", label="Menu / Pause")
    assert (keys["pad.map.cross"].default, keys["pad.map.dpad_up"].default, keys["pad.map.analog"].default) == ("96", "19", "0")
    assert (keys["systemDir"].type, keys["romsDirs"].type) == ("path", "string")
    assert scan.where[key_item(PREFS, ("pad.menu.keycode",))] == f"{MAPPINGS}:16"


def test_the_places_build_version_and_input():
    facts = scanned().facts
    grant = (Mover("picker", kept="grant"),)
    assert facts.places == {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", "shared_prefs/ARMSX2.xml"),)),
        "bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)),
        "data": Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=grant, marker="PCSX2-Android.ini"),
        "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=grant),
        "saves": Place("folder", purpose="saves", at=(Alternative("data", "memcards"),)),
        "states": Place("folder", purpose="states", at=(Alternative("data", "sstates"),)),
    }
    assert (facts.build, facts.version, facts.input, facts.systems) == (Build("com.armsx2", "github", 37), "3.0.5", Input("by_keycode", None), None)


def test_every_item_says_where_it_was_found():
    scan = scanned()
    items = {key_item(key.file, key.key) for key in scan.facts.keys} | {place_item(name) for name in scan.facts.places} | {"build", "version", "input"}
    assert set(scan.where) == items


def test_a_scan_that_isnt_told_its_release_is_a_scanner_problem():
    with pytest.raises(ScanError, match="names no version, and the scan wasn't told its release"):
        scanned(release=None)


@pytest.mark.parametrize(
    "old, new, message",
    [
        ('MENU("pad.menu.keycode", "Menu / Pause"),', 'MENU("pad.menu.keycode", R.string.menu),', r"ControllerMappings\.kt:16: not an entry of the hotkey list this scanner reads: MENU"),
        ('Action("cross", "Cross", ', 'Action("cross", label = "Cross", ', r"ControllerMappings\.kt:6: not an entry of the bind list this scanner reads: Action"),
        ('200, KeyEvent.KEYCODE_UNKNOWN),', '200, KeyEvent.KEYCODE_ASSIST),', r"ControllerMappings\.kt:8: analog's default is KEYCODE_ASSIST, whose number this scanner doesn't know"),
        ('MOD_SUFFIX = ".mod"', 'MOD_SUFFIX = ".held"', r"ControllerMappings\.kt: the hotkey list no longer has"),
        ('"Fast Forward (toggle)"', '"Fast Forward \\u0028toggle)"', r"ControllerMappings\.kt:19: not an entry of the hotkey list this scanner reads"),
        ('"pad.saveslot0.keycode"', '"pad.menu.keycode"', r"ControllerMappings\.kt:20: pad\.menu\.keycode is listed twice, first at .*ControllerMappings\.kt:16"),
        ('"cross", "Cross"', '"dpad_up", "Cross"', r"ControllerMappings\.kt:6: pad\.map\.dpad_up is listed twice, first at .*ControllerMappings\.kt:5"),
        ("KEYCODE_UNKNOWN),\n    )\n", "KEYCODE_UNKNOWN),\n    )\n        .plus(moreActions)\n", r"ControllerMappings\.kt:9: the bind list goes on after its last entry"),
        ('KEY_PREFIX = "pad.map."', 'KEY_PREFIX = "pad.bind."', r"ControllerMappings\.kt: the bind list no longer has"),
    ],
)
def test_a_changed_hotkey_or_bind_list_is_a_scanner_problem(old, new, message):
    with pytest.raises(ScanError, match=message):
        scanned(**edited(MAPPINGS, old, new))


def test_an_empty_list_and_one_that_never_ends_are_scanner_problems():
    start, rest = MAPPINGS_KT.split("    enum class SysHotkey", 1)
    header, body = rest.split("\n", 1)
    _entries, after = body.split("\n    }\n", 1)
    with pytest.raises(ScanError, match="the hotkey list is empty"):
        scanned(files={MAPPINGS: f"{start}    enum class SysHotkey{header}\n    }}\n{after}"})
    with pytest.raises(ScanError, match="the hotkey list never ends"):
        scanned(files={MAPPINGS: f"{start}{after}\n    enum class SysHotkey{header}\n        // nothing after this\n"})


@pytest.mark.parametrize(
    "path, old, new, message",
    [
        (RUNTIME, "            resolved.applyTo()\n", "", PUSH),
        (RUNTIME, "            resolved.applyTo()\n", "            // resolved.applyTo()\n", PUSH),
        (RUNTIME, "            resolved.applyTo()\n        }\n", "        }\n        fun onExport() {\n            resolved.applyTo()\n        }\n", PUSH),
        (CONFIG, "NativeApp.setSetting", "Store.set", PUSH),
        (NATIVE, "Host::SetBaseStringSettingValue", "Host::Drop", PUSH),
        (SETUP, "val folderPicker =", "val romPicker =", "the ROM folders' picker no longer has"),
        (SETUP_MODEL, 'putString("systemDir", selected)', 'putString("dataDir", selected)', "the data folder's pick no longer has"),
        (SETUP, "context.contentResolver.takePersistableUriPermission(u, FLAGS)", "keep(u)", "the data folder's picker no longer has"),
        (SETUP_MODEL, "context.contentResolver.takePersistableUriPermission(uri, FLAGS)", "keep(uri)", "a ROM folder's pick no longer has"),
        (CARDS, '"memcards"', '"cards"', "the memory card folder no longer has"),
        (CORE, '"sstates"', '"states"', "the save state folder no longer has"),
        (GRADLE, "targetSdk = 37", "targetSdk = libs.versions.target.get()", "no targetSdk this scanner reads"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            targetSdk = 36\n', "targetSdk is set somewhere this scanner doesn't read"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            applicationIdSuffix = ".gh"\n', "applicationIdSuffix is set somewhere this scanner doesn't read"),
        (RELEASE_APK, ":app:assembleGithubRelease", ":app:assemblePlayRelease", "the release build no longer has"),
        (WORKFLOW, 'ref="refs/tags/$VN"', 'ref="refs/tags/v$VN"', "the version name's way from the tag to the build no longer has"),
        (RELEASE_TARGETS, 'VN="$VN"', 'VN="$VN-x"', "the version name's way from the tag to the build no longer has"),
    ],
)
def test_a_fact_that_moved_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        scanned(**edited(path, old, new))


def test_the_named_files_are_fetched_in_one_go_before_any_is_read():
    calls = []

    class Recording(DictTree):
        def fetch(self, paths):
            calls.append((sorted(paths), len(self.reads)))

    armsx2.scan(Recording(FILES, "3.0.5"))
    assert calls[0] == (sorted(armsx2.FILES), 0) and len(calls) == 2  # then the sweep's own


def test_newest_is_the_packs_github_pick(tmp_path):
    def release(tag, date, prerelease=False):
        assets = [{"name": f"ARMSX2-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}]
        return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": assets}

    class Tags:
        root = tmp_path

        def tags(self, url):
            return {name: f"{name}-commit" for name in ("3.0.4", "3.0.5", "3.0.6", "nightly-20261220")}  # 3.0.6: tagged, not released

    entry = {"id": "com.armsx2", "name": "ARMSX2", "url": "https://github.com/ARMSX2/ARMSX2", "overrideSource": "GitHub",
             "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True, "sortMethodChoice": "date"})}
    pack = "https://example.invalid/obtainium-emulation-pack-v9.0.0.json"
    web = FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": pack}]}),
        pack: json.dumps({"apps": [entry]}),
        "https://api.github.com/repos/ARMSX2/ARMSX2/releases?per_page=100": json.dumps(
            [release("3.0.5", "2026-12-22T16:53:39Z"), release("nightly-20261220", "2026-12-23T00:00:00Z", prerelease=True), release("3.0.4", "2026-12-18T03:38:11Z")]
        ),
    })
    picked = armsx2.newest(Tags(), Http(transport=web), tmp_path / "packs")
    assert (picked.name, picked.ref, picked.commit) == ("3.0.5", "refs/tags/3.0.5", "3.0.5-commit")


def test_a_new_file_that_uses_the_apps_accessor_is_a_scanner_problem():
    new = PKG + "ui/NewThing.kt"
    with pytest.raises(ScanError, match=r"ui/NewThing\.kt:3 touches mainactivityruntime\.prefs, and the scanner neither parses it nor lists it as unread"):
        scanned(files={new: 'package com.armsx2.ui\n\nval on = MainActivityRuntime.prefs.getBoolean("new.thing", true)\n'})
    for line in ("import com.armsx2.runtime.MainActivityRuntime.Companion.prefs", "SharedPreferences own;", "MainActivityRuntime.Companion.getPrefs();", "RecentGamesAccess.prefs(this)"):
        with pytest.raises(ScanError, match=r"ui/NewThing\.kt:1 touches "):
            scanned(files={new: line + "\n"})
    scanned(files={new: "package com.armsx2.ui\n\nval on = true\n"})
    scanned(files={PKG.replace("/main/", "/play/") + "Play.kt": "MainActivityRuntime.prefs"})  # not in the release


def test_the_unread_list_names_each_file_once():
    paths = [entry.path for entry in SPEC.unread]
    assert len(paths) == len(set(paths)) == 81 and MAPPINGS in paths and RUNTIME in paths
```

- [ ] **Step 2: See it fail.** `uv run pytest -q tests/test_scan_armsx2.py`. Expected: `ImportError: cannot import name 'armsx2'`.

- [ ] **Step 3: The scanner.** Create `src/reap/scan/apps/armsx2.py`. The reasons in `unread` were checked against the preference keys each file reads and writes at `3.0.5`:

```python
"""ARMSX2's scanner: its hotkeys, controller binds and places, read from ARMSX2/ARMSX2's Kotlin, C++ and build files.

ARMSX2 (a PCSX2 fork) keeps its settings as one JSON string, `config.global`, in the private preferences file ARMSX2.xml,
and pushes them into PCSX2-Android.ini at every game start (Settings.applyTo). So the INI is not a place: a value written
there is undone. The scanner pins that push, because an ARMSX2 that stops doing it could take its settings by file.

Files read:

- input/ControllerMappings.kt: the 48 hotkeys (enum SysHotkey: a preferences key and a label, plus the ".mod" key for
  the button held with it) and the 25 controller binds (the actions list: an id under "pad.map.", a label and a default
  keycode). Every line of the two lists must be read, or the scan is a scanner problem;
- runtime/MainActivityRuntime.kt: the preferences file's name, the three folder keys, the default data folder, the fixed
  BIOS folder, and the push at a game start; config/Settings.kt and native-lib.cpp: where the push goes;
- ui/onboarding/: the data and ROM folder picks, each with its persistable grant;
- ui/memorycards/, ui/saves/ and pcsx2/Pcsx2Config.cpp: the memory card and save state folders. The core would take
  others from [Folders] in the INI, but the app's own screens read the folders under the data folder, so nothing moves
  these places but the data folder;
- app/build.gradle.kts, the two release scripts under tools/ and .github/workflows/release.yml: the build. The source
  names no version: the workflow passes the release's tag through both scripts as the version name, so the version is the
  release's name.

The release is the one the pack installs: ARMSX2's workflow tags a commit before it builds, and leaves a draft.

The sweep marks a file by the type's name, by MainActivityRuntime.prefs, the one accessor the app shares, or by
RecentGamesAccess.prefs. Every marked file is listed as unread with its reason, ControllerMappings.kt too, since only
its two lists are read.

A `//` comment never counts: a token or an entry that is commented out has gone.
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.android import Layout, Spec, Unread
from reap.scan.apps.cpp import find, strip_comment
from reap.scan.gitcache import GitCache
from reap.scan.models import KEYCODES
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/ARMSX2/ARMSX2.git"
PACK_ID = "com.armsx2"
FLAVOR = "github"
ROOT = "platforms/android/"
MAIN = ROOT + "app/src/main/java/"
PKG = MAIN + "com/armsx2/"
MAPPINGS = PKG + "input/ControllerMappings.kt"
RUNTIME = PKG + "runtime/MainActivityRuntime.kt"
CONFIG = PKG + "config/Settings.kt"
SETUP = PKG + "ui/onboarding/OnboardingScreen.kt"
SETUP_MODEL = PKG + "ui/onboarding/OnboardingViewModel.kt"
CARDS = PKG + "ui/memorycards/MemoryCardViewModel.kt"
STATES = PKG + "ui/saves/SaveCatalog.kt"
NATIVE = ROOT + "app/src/main/cpp/native-lib.cpp"
CORE = "pcsx2/Pcsx2Config.cpp"
GRADLE = ROOT + "app/build.gradle.kts"
RELEASE_APK = ROOT + "tools/build-release-apk.sh"
RELEASE_TARGETS = ROOT + "tools/build-release-targets.sh"
WORKFLOW = ".github/workflows/release.yml"
FILES = (MAPPINGS, RUNTIME, CONFIG, SETUP, SETUP_MODEL, CARDS, STATES, NATIVE, CORE, GRADLE, RELEASE_APK, RELEASE_TARGETS, WORKFLOW)
PREFS = "ARMSX2.xml"
INI = "PCSX2-Android.ini"

# A label with an escape or a template isn't read: it isn't the text the app shows.
_HOTKEY = re.compile(r'^\w+\("(?P<key>[\w.]+)", "(?P<label>[^"\\$]+)"\),$')
_ACTION = re.compile(r'^Action\("(?P<id>\w+)", "(?P<label>[^"\\$]+)", [\w.]+, KeyEvent\.KEYCODE_(?P<code>\w+)\),$')
_APP_ID = re.compile(r'gradleProperty\("armsx2\.applicationId"\)\.orElse\("([\w.]+)"\)')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)$")

# The sweep reads only `settings`: ARMSX2 has no preference screens.
LAYOUT = Layout(java=MAIN, main_screen="", screen_dirs=(), arrays="", strings="", values=(), settings=ROOT + "settings.gradle.kts")


def _unread(folder: str, *files: tuple[str, str]) -> tuple[Unread, ...]:
    return tuple(Unread(folder + path, why) for path, why in files)


SPEC = Spec(
    code_files=(),
    constants_from=(),
    secrets=frozenset(),
    built=("main", "github"),
    unbuilt=("androidTest", "play", "test", "testGithub"),
    markers=(
        "sharedpreferences",
        "mainactivityruntime.prefs",
        "mainactivityruntime.companion.prefs",  # an import of the accessor
        "mainactivityruntime.companion.getprefs",  # the same from Java
        "recentgamesaccess.prefs",
    ),
    unread=_unread(
        PKG,
        ("BackupManager.kt", "the backup zip: copies the preferences files whole, and names no key"),
        ("BatteryWatcher.kt", "battery and heat warnings"),
        ("BootIntro.kt", "the custom intro's name"),
        ("BootSplashActivity.kt", "the boot logo switch"),
        ("ControllerSkinStore.kt", "the active controller skin, global and per game"),
        ("CoverRegionIndex.kt", "the cover art's region"),
        ("CustomDriver.kt", "Turnip driver options"),
        ("DiscordPresence.kt", "Discord switches, and its sign-in tokens, which reap must never print"),
        ("DriverUpdateOffer.kt", "the last driver offer answered"),
        ("GameInfo.kt", "the library's layout, cover source, categories, English titles, custom names and hidden games"),
        ("LibraryMusic.kt", "the library's music"),
        ("MemoryCardBackup.kt", "the memory card backup switch"),
        ("MenuSfx.kt", "menu sounds"),
        ("OverlayRepo.kt", "moves two keys older versions used into config.global, and removes them"),
        ("PauseMusic.kt", "the pause menu's music"),
        ("PlayTime.kt", "play times and achievement counts per game"),
        ("RaLibrary.kt", "the RetroAchievements library's cache, user name and web key, which reap must never print"),
        ("RetroAchievementsHostOverrideReceiver.java", "a RetroAchievements host override, in a preferences file of its own"),
        ("SecondScreen.kt", "the second screen's panel"),
        ("SecondScreenTiles.kt", "the second screen's tiles"),
        ("Thermals.kt", "the temperature readout"),
        ("arcade/Arcade.kt", "removes arcadeBios, a key older versions used"),
        ("arcade/ArcadeControls.kt", "arcade binds, one key per arcade game"),
        ("arcade/ArcadeLibrary.kt", "when the arcade files were last read"),
        ("bugreport/BugReport.kt", "opens armsx2_bugreport, the bug reports' own preferences file"),
        ("bugreport/CrashMarker.kt", "the crash marker, in armsx2_bugreport"),
        ("bugreport/ReportCollector.kt", "reads two performance switches into a bug report"),
        ("bugreport/ReportHistory.kt", "the bug reports sent, in armsx2_bugreport"),
        ("config/AutoTuneStore.kt", "what auto-tune changed for each game"),
        ("config/ConfigStore.kt", "config.global, the settings in one JSON string; config.game.<serial>, a game's own; and what is left of older versions' keys"),
        ("data/library/GameLibraryRepository.kt", "the game library's cache and recent games"),
        ("data/library/RecentGamesAccess.kt", "which apps may read the recent games"),
        ("data/library/RecentGamesAccessActivity.kt", "asks whether an app may read the recent games"),
        ("data/library/RecentGamesContentProvider.kt", "shares the recent games with other apps"),
        ("i18n/I18n.kt", "the app's language"),
        ("input/AxisMapping.kt", "an axis map per controller, keyed by its descriptor"),
        ("input/ControllerMappings.kt", "read for its two lists; also holds stick, trigger, gyro, rumble and turbo keys, mapping profiles, and player 2's and per-game binds"),
        ("input/Lightgun.kt", "the light gun"),
        ("input/PadRouter.kt", "which controller plays which player"),
        ("input/UsbDevices.kt", "the emulated USB devices"),
        ("input/UsbRumble.kt", "taking a USB pad over for rumble"),
        ("memcard/MemcardCovers.kt", "memory card icons as covers"),
        ("memcard/OnlineIcons.kt", "the online icons' cache tags"),
        ("remoteplay/RemotePlayTouchPad.kt", "remote play's options, in the remoteplay preferences file"),
        ("runtime/AynClocks.kt", "underclocking on AYN and Retroid handhelds"),
        ("runtime/MainActivityRuntime.kt", "read for the file's name and the folder keys; also holds the setup state, and switches for autosave, fast-forward speed, performance, Back, exit and messages"),
        ("runtime/TvMode.kt", "TV mode"),
        ("ui/InGameOverlay.kt", "the on-screen display's mode"),
        ("ui/QuickMenuSide.kt", "the quick menu's side"),
        ("ui/ScreenPinning.kt", "blocking the Home button"),
        ("ui/UiScale.kt", "the interface's scale"),
        ("ui/achievements/AchievementsViewModel.kt", "the achievement sound"),
        ("ui/bios/BiosManagerViewModel.kt", "writes bios, a key the scanner lists"),
        ("ui/emulation/SessionOrder.kt", "the in-game menu's order"),
        ("ui/home/HomeViewModel.kt", "the library's layout"),
        ("ui/home/LibraryBackground.kt", "the library's background and which screensaver it shows"),
        ("ui/home/LibraryKeyboard.kt", "which keyboard the library uses"),
        ("ui/home/LibraryScreensaver.kt", "the library's screensaver"),
        ("ui/home/MemcardIconViewer.kt", "the icon viewer's bookmark"),
        ("ui/onboarding/OnboardingViewModel.kt", "writes systemDir and bios, keys the scanner lists, and removes biosDir, a key older versions used"),
        ("ui/ps2/Ps2Clock.kt", "PS2 mode's clock"),
        ("ui/ps2/Ps2Covers.kt", "PS2 mode's browser: its colour, icons or covers, and whether leaving asks first"),
        ("ui/ps2/Ps2Dvd.kt", "PS2 mode's DVD player"),
        ("ui/ps2/Ps2History.kt", "PS2 mode's play history"),
        ("ui/ps2/Ps2InGame.kt", "PS2 mode's in-game menu"),
        ("ui/ps2/Ps2Media.kt", "PS2 mode's media folders"),
        ("ui/ps2/Ps2Mode.kt", "PS2 mode's switch and aspect"),
        ("ui/ps2/Ps2Music.kt", "PS2 mode's music"),
        ("ui/ps2/Ps2Ui.kt", "PS2 mode's settings list"),
        ("ui/saves/SaveManagerViewModel.kt", "a title for each game's saves"),
        ("ui/saves/SaveStatePicker.kt", "the autosave switches"),
        ("ui/settings/AppTab.kt", "the switch that shares recent games"),
        ("ui/settings/HotkeysTab.kt", "two switches beside the hotkeys: Back opens the menu, and Close Game returns to the launcher"),
        ("ui/settings/OverlayTab.kt", "hotkey messages and the start-up notice"),
        ("ui/settings/PerformanceTab.kt", "two performance switches"),
        ("ui/textures/TextureManagerViewModel.kt", "the texture packs' size cache"),
        ("ui/theme/Theme.kt", "the theme, the boot logo, the toolbar, the library's search, recents and opacity, and the launcher's orientation"),
        ("ui/touch/TouchControls.kt", "the on-screen controls, and macros, each of which a controller button can also start (touch.macro.phys.<id>)"),
    )
    + _unread(MAIN, ("org/libsdl/app/HIDDeviceManager.java", "SDL's own file, hidapi: an id per USB or Bluetooth device"))
    + _unread(ROOT + "app/src/github/java/com/armsx2/", ("update/UpdaterEntry.kt", "the in-app updater"))
    + _unread(
        ROOT + "app/src/main/cpp/3rdparty/sdl3/android-project/app/src/main/java/",
        ("org/libsdl/app/HIDDeviceManager.java", "SDL's sample Android project, kept with its source and not built into the app"),
    ),
    beyond=(
        "ARMSX2.xml's other keys, among them config.global, the app's settings in one JSON string, and Discord and RetroAchievements sign-in data",
        "a new key in a file the sweep lists, and a file that reaches the preferences with none of the sweep's marks on one line: by another helper, or by the accessor written some other way",
        "setup's SD card choice, which moves the data folder to the card's own Android/data/com.armsx2/files with no picker and no grant, in systemDir alone",
        f"{INI}'s keys: the app writes its settings over them at every game start",
        "gamesettings/<serial>_<CRC>.ini, a game's settings, written from the preferences",
        "armsx2-settings.json, a copy of the settings, read only by an install that has none",
        "achievements.ini, which holds the RetroAchievements token",
        "inputprofiles/<name>.pad.json, saved controller maps",
        "[Folders] in the INI, which moves the core's memory cards and save states but not where the app's own screens look",
        "the BIOS images: any file name, recognised by their contents",
    ),
)
BEYOND = SPEC.beyond


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for com.armsx2, at its tag's commit. The pack is cached where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def scan(tree: Tree) -> Scan:
    tree.fetch(FILES)
    lines = {path: _lines(tree.read(path), path) for path in FILES}
    where: dict[str, str] = {}
    build, where["build"] = _build(lines)
    version, where["version"] = _version(tree.release, lines)
    places = _places(lines, where)
    keys = _hotkeys(lines[MAPPINGS], where) + _binds(lines[MAPPINGS], where) + _folder_keys(lines[RUNTIME], where)
    where["input"] = f"{MAPPINGS}:{find(lines[MAPPINGS], 'put(physical, action.targetKeyCode)', MAPPINGS, 'the bind lookup')}"
    _pins(lines)
    android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys)), where)


def _lines(text: str, path: str) -> list[str]:
    """The file's lines, without // comments where the language has them, so nothing commented out is read."""
    lines = text.splitlines()
    if path.endswith((".kt", ".kts", ".cpp")):
        lines = [strip_comment(line).rstrip() if "//" in line else line.rstrip() for line in lines]
    return lines


# --- keys --------------------------------------------------------------------------------------------


def _entries(lines: list[str], opening: str, closing: str, pattern: re.Pattern[str], what: str) -> list[tuple[int, re.Match[str]]]:
    """Each entry of a list in ControllerMappings.kt, with its 1-based line: every line from `opening` to `closing` but
    the blank ones must match `pattern`, so a new shape of entry is a scanner problem, and so is a call on the list that
    follows it, which could add entries."""
    start = find(lines, opening, MAPPINGS, what)
    found = []
    for number, line in enumerate(lines[start:], start + 1):
        text = line.strip()
        if line == closing:
            if not found:
                raise ScanError(f"{MAPPINGS}:{start}: {what} is empty")
            if next((after.strip() for after in lines[number:] if after.strip()), "").startswith("."):
                raise ScanError(f"{MAPPINGS}:{number}: {what} goes on after its last entry, which this scanner doesn't read")
            return found
        if not text:
            continue
        match = pattern.match(text)
        if match is None:
            raise ScanError(f"{MAPPINGS}:{number}: not an entry of {what} this scanner reads: {text}")
        found.append((number, match))
    raise ScanError(f"{MAPPINGS}:{start}: {what} never ends")


def _key(where: dict[str, str], line: str, name: str, kind: str, default: str | None = None, label: str | None = None) -> Key:
    item = key_item(PREFS, (name,))
    if item in where:
        raise ScanError(f"{line}: {name} is listed twice, first at {where[item]}")
    where[item] = line
    return Key(PREFS, (name,), kind, default=default, label=label)


def _hotkeys(lines: list[str], where: dict[str, str]) -> list[Key]:
    """Two keys for each hotkey, both unbound (0) by default: its button, and the button held with it."""
    what = "the hotkey list"
    for token in (
        'private const val MOD_SUFFIX = ".mod"',
        "MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)",
        "MainActivityRuntime.prefs.getInt(h.prefKey + MOD_SUFFIX, KeyEvent.KEYCODE_UNKNOWN)",
    ):
        find(lines, token, MAPPINGS, what)
    return [
        _key(where, f"{MAPPINGS}:{number}", match["key"] + suffix, "button", "0", match["label"])
        for number, match in _entries(lines, "enum class SysHotkey(val prefKey: String, val label: String) {", "    }", _HOTKEY, what)
        for suffix in ("", ".mod")
    ]


def _binds(lines: list[str], where: dict[str, str]) -> list[Key]:
    """Player 1's binds, each the Android keycode of the button that sends it; 0 is unbound."""
    what = "the bind list"
    for token in ('private const val KEY_PREFIX = "pad.map."', "resolveInt(playerPrefix(player) + KEY_PREFIX + action.id, action.defaultPhysicalKeyCode)"):
        find(lines, token, MAPPINGS, what)
    keys = []
    for number, match in _entries(lines, "val actions = listOf(", "    )", _ACTION, what):
        code = match["code"]
        if code != "UNKNOWN" and code not in KEYCODES:
            raise ScanError(f"{MAPPINGS}:{number}: {match['id']}'s default is KEYCODE_{code}, whose number this scanner doesn't know")
        default = "0" if code == "UNKNOWN" else str(KEYCODES[code])
        keys.append(_key(where, f"{MAPPINGS}:{number}", "pad.map." + match["id"], "button", default, match["label"]))
    return keys


def _folder_keys(runtime: list[str], where: dict[str, str]) -> list[Key]:
    """The picked data folder and BIOS file, as paths, and the picked ROM folders, a JSON list of picker URIs."""
    return [
        _key(where, f"{RUNTIME}:{find(runtime, f'prefs.getString({chr(34)}{name}{chr(34)}, null)', RUNTIME, what)}", name, kind)
        for name, kind, what in (("systemDir", "path", "the data folder's key"), ("bios", "path", "the BIOS file's key"), ("romsDirs", "string", "the ROM folders' key"))
    ]


# --- places ------------------------------------------------------------------------------------------


def _within(lines: list[str], opening: str, tokens: tuple[str, ...], path: str, context: str) -> int:
    """The 1-based line of `opening`, a declaration whose body (to the line closing it at its own indent) holds every
    token."""
    start = find(lines, opening, path, context)
    first = lines[start - 1]
    indent = first[: len(first) - len(first.lstrip())]
    end = next((index for index in range(start, len(lines)) if lines[index].rstrip() == indent + "}"), None)
    if end is None:
        raise ScanError(f"{path}:{start}: {context} never ends")
    for token in tokens:
        find(lines[start:end], token, path, context)
    return start


def _places(lines: dict[str, list[str]], where: dict[str, str]) -> dict[str, Place]:
    runtime = lines[RUNTIME]
    grant = "contentResolver.takePersistableUriPermission("
    places: dict[str, Place] = {}

    def place(name: str, path: str, line: int, value: Place) -> None:
        places[name] = value
        where[place_item(name)] = f"{path}:{line}"

    place(PREFS, RUNTIME, find(runtime, 'getSharedPreferences("ARMSX2", MODE_PRIVATE)', RUNTIME, "the preferences file"),
          Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)))
    place("bios", RUNTIME, find(runtime, 'File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")', RUNTIME, "the BIOS folder"),
          Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)))
    # The default data folder, unless setup's "Custom folder" picked one: the picker, its grant, and systemDir.
    default = find(runtime, "context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath", RUNTIME, "the default data folder")
    find(runtime, "val chosen = systemDirPosix() ?: return internalDataRoot(context)", RUNTIME, "the data folder")
    _within(lines[SETUP], "val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree())",
            (grant, "?.let(viewModel::selectCustomStorage)"), SETUP, "the data folder's picker")
    find(lines[SETUP_MODEL], 'putString("systemDir", selected)', SETUP_MODEL, "the data folder's pick")
    place("data", RUNTIME, default, Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=(Mover("picker", kept="grant"),), marker=INI))
    find(lines[SETUP], "val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree())", SETUP, "the ROM folders' picker")
    picked = _within(lines[SETUP_MODEL], "fun addGameFolder(uri: Uri) {", (grant, "MainActivityRuntime.setRomsDirs(updated)"), SETUP_MODEL, "a ROM folder's pick")
    place("roms", SETUP_MODEL, picked, Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)))
    # The core's defaults and the app's own screens must agree on both folders.
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards")', CORE, "the memory card folder")
    cards = find(lines[CARDS], 'File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")', CARDS, "the memory card folder")
    place("saves", CARDS, cards, Place("folder", purpose="saves", at=(Alternative("data", "memcards"),)))
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "Savestates", "sstates")', CORE, "the save state folder")
    states = find(lines[STATES], 'listOf("sstates", "savestates").map { File(base, it) }', STATES, "the save state folder")
    place("states", STATES, states, Place("folder", purpose="states", at=(Alternative("data", "sstates"),)))
    return places


def _pins(lines: dict[str, list[str]]) -> None:
    """What makes PCSX2-Android.ini an output, not a place: a game start pushes the settings into it. Each token is
    looked for in the function that does the pushing, so the call moving elsewhere is noticed too."""
    context = "the push of the settings into the INI at a game start"
    _within(lines[RUNTIME], "private fun applyRendererPrefs() {", ("resolved.applyTo()",), RUNTIME, context)
    _within(lines[CONFIG], "private fun put(section: String, key: String, type: String, value: String) {",
            ("NativeApp.setSetting(section, key, type, value)",), CONFIG, context)
    _within(lines[NATIVE], "Java_kr_co_iefriends_pcsx2_NativeApp_setSetting(",
            ("Host::SetBaseStringSettingValue(section.c_str(), key.c_str(), value.c_str());",), NATIVE, context)
    find(lines[NATIVE], f'Path::Combine(EmuFolders::DataRoot, "{INI}");', NATIVE, context)


# --- build and version -------------------------------------------------------------------------------


def _build(lines: dict[str, list[str]]) -> tuple[Build, str]:
    gradle = lines[GRADLE]
    find(lines[RELEASE_APK], ":app:assembleGithubRelease", RELEASE_APK, "the release build")
    find(gradle, f'create("{FLAVOR}") {{', GRADLE, "the release's flavor")
    app_id = next((match[1] for line in gradle if (match := _APP_ID.search(line))), None)
    target = next(((number, int(match[1])) for number, line in enumerate(gradle, 1) if (match := _TARGET.match(line))), None)
    if app_id is None or target is None:
        raise ScanError(f"{GRADLE}: no {'application id' if app_id is None else 'targetSdk'} this scanner reads")
    for token, count in (("applicationIdSuffix", 0), ("targetSdk", 1)):  # a flavor or build type that changes either
        if sum(token in line for line in gradle) != count:
            raise ScanError(f"{GRADLE}: {token} is set somewhere this scanner doesn't read")
    return Build(app_id, FLAVOR, target[1]), f"{GRADLE}:{target[0]}"


def _version(release: str | None, lines: dict[str, list[str]]) -> tuple[str, str]:
    """The release's name: the workflow tags the version it is given, and the build takes it as the version name."""
    if release is None:
        raise ScanError("ARMSX2's source names no version, and the scan wasn't told its release")
    context = "the version name's way from the tag to the build"
    for path, token in (
        (WORKFLOW, "VN: ${{ inputs.version }}"),
        (WORKFLOW, 'ref="refs/tags/$VN"'),
        (WORKFLOW, 'tools/build-release-targets.sh "${{ matrix.target }}"'),
        (RELEASE_TARGETS, 'VC="$VC" VN="$VN" "$HERE/build-release-apk.sh" "$out"'),
    ):
        find(lines[path], token, path, context)
    return release, f"{RELEASE_APK}:{find(lines[RELEASE_APK], '-Parmsx2.versionName=' + chr(34) + '$VN' + chr(34), RELEASE_APK, context)}"
```

- [ ] **Step 4: Register it.** Apply:

```diff
diff --git c/src/reap/scan/apps/__init__.py i/src/reap/scan/apps/__init__.py
index 0b8c940..7d6c497 100644
--- c/src/reap/scan/apps/__init__.py
+++ i/src/reap/scan/apps/__init__.py
@@ -2,10 +2,11 @@
 
 Each scanner module has SOURCE (its repository), newest(cache) -> Release, and `scan(tree) -> Scan`, where
-`tree.read(path)` returns a file's text at the release's commit or raises ScanError and `tree.paths(prefix)`
-lists the commit's files; and `BEYOND`, the storage it knows it leaves alone. A Scan's `where` names the path and
+`tree.read(path)` returns a file's text at the release's commit or raises ScanError, `tree.paths(prefix)` lists the
+commit's files, `tree.fetch(paths)` brings many of them in one go before they're read, and `tree.release` is the
+release's name; and `BEYOND`, the storage it knows it leaves alone. A Scan's `where` names the path and
 line behind every item, for the report; the stored scan keeps none of it.
 """
 
-from reap.scan.apps import esde, melonds, ppsspp, retroarch, watermelonds
+from reap.scan.apps import armsx2, esde, melonds, ppsspp, retroarch, watermelonds
 
-SCANNERS = {"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds}
+SCANNERS = {"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds, "armsx2": armsx2}
```

- [ ] **Step 5: Both suites.** Expected: 1248 passed, 1 skipped on each Python.

- [ ] **Step 6: The real source (network; it reads the pack through GitHub's API).** `uv run reap-scan apps scan armsx2`. Expected at `3.0.5`: `armsx2 3.0.5 (c1bd6b2) against no stored scan`, then `No stored scan yet: 124 keys in 6 places. Accept to store them.` **A newer release** may show a new marked file as a scanner problem: read the file, add it to `unread` with its reason, update the count in `test_the_unread_list_names_each_file_once`, and say so in the task file. A problem of any other kind: stop and report it.

- [ ] **Step 7: Commit.** `reap-scan: a scanner knows its release and fetches only the files it reads`

---

### Task 2: ARMSX2's scanner

**Files:**
- Create: `src/reap/scan/apps/armsx2.py`
- Modify: `src/reap/scan/apps/__init__.py`
- Test: `tests/test_scan_armsx2.py`

**Interfaces:**
- Consumes: Task 1's `Tree.release`, `Tree.fetch` and `DictTree(files, release)`; `android.sweep(tree, spec, parsed, opened, layout=…)`; `release.pack_release`; `cpp.find`; `KEYCODES` in `reap.scan.models`.
- Produces: `armsx2.SOURCE`, `newest(cache, http=None, pack_dir=None) -> Release`, `scan(tree) -> Scan`, `SPEC`, `BEYOND`, `FILES`.

- [ ] **Step 1: The failing test.** Create `tests/test_scan_armsx2.py`:

```python
"""ARMSX2's scanner on a made-up tree in the shape of its source at 3.0.5."""

import json

import pytest

from reap.appdata import Alternative, Build, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import armsx2
from reap.scan.apps.armsx2 import CARDS, CONFIG, CORE, GRADLE, LAYOUT, MAPPINGS, NATIVE, PKG, PREFS, RELEASE_APK, RELEASE_TARGETS, RUNTIME, SETUP, SETUP_MODEL, SPEC, STATES, WORKFLOW
from reap.scan.tree import DictTree
from tests.fakenet import FakeWeb

MAPPINGS_KT = '''package com.armsx2.input

object ControllerMappings {
    val actions = listOf(
        Action("dpad_up", "D-Pad Up", KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_UP),
        Action("cross", "Cross", KeyEvent.KEYCODE_BUTTON_A, KeyEvent.KEYCODE_BUTTON_A),
        // The DualShock2 Analog button.
        Action("analog", "Analog (toggle)", 200, KeyEvent.KEYCODE_UNKNOWN),
    )

    private const val KEY_PREFIX = "pad.map."
    fun physicalFor(action: Action, player: Int = 0): Int =
        resolveInt(playerPrefix(player) + KEY_PREFIX + action.id, action.defaultPhysicalKeyCode)

    enum class SysHotkey(val prefKey: String, val label: String) {
        MENU("pad.menu.keycode", "Menu / Pause"),

        // Bindable screenshot.
        FAST_FORWARD_TOGGLE("pad.fastforwardtoggle.keycode", "Fast Forward (toggle)"),
        SAVE_SLOT_0("pad.saveslot0.keycode", "Save State To Slot 0"),  // slot 0
    }

    private const val MOD_SUFFIX = ".mod"
    private fun build() { put(physical, action.targetKeyCode) }
    fun hotkeyCode(h: SysHotkey): Int =
        MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)
    fun hotkeyModCode(h: SysHotkey): Int =
        MainActivityRuntime.prefs.getInt(h.prefKey + MOD_SUFFIX, KeyEvent.KEYCODE_UNKNOWN)
}
'''
RUNTIME_KT = '''package com.armsx2.runtime

        fun internalBiosDir(context: Context): File =
            File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")
        private fun internalDataRoot(context: Context): String =
            context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath
        private fun resolveDataRoot(context: Context): String {
            val chosen = systemDirPosix() ?: return internalDataRoot(context)
            return chosen
        }
        private fun applyRendererPrefs() {
            resolved.applyTo()
        }
        prefs = applicationContext.getSharedPreferences("ARMSX2", MODE_PRIVATE)
        systemDir.value = prefs.getString("systemDir", null)
        bios.value = prefs.getString("bios", null)
            val newJson = prefs.getString("romsDirs", null)
'''
SETUP_KT = '''    val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        uri?.let(viewModel::addGameFolder)
    }
    val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        uri?.let { u ->
            runCatching {
                context.contentResolver.takePersistableUriPermission(u, FLAGS)
            }
            com.armsx2.runtime.MainActivityRuntime.resolveTreeUriToPosix(u.toString())
                ?.let(viewModel::selectCustomStorage)
        }
    }
'''
MODEL_KT = '''    fun addGameFolder(uri: Uri) {
        runCatching {
            context.contentResolver.takePersistableUriPermission(uri, FLAGS)
        }
        MainActivityRuntime.setRomsDirs(updated)
    }
                if (!MainActivityRuntime.prefs.edit().putString("systemDir", selected).commit()) {
'''
FILES = {
    LAYOUT.settings: 'rootProject.name = "ARMSX2"\ninclude(":app")\n',
    MAPPINGS: MAPPINGS_KT,
    RUNTIME: RUNTIME_KT,
    CONFIG: '''    private fun put(section: String, key: String, type: String, value: String) {
        else NativeApp.setSetting(section, key, type, value)
    }
''',
    SETUP: SETUP_KT,
    SETUP_MODEL: MODEL_KT,
    CARDS: '    private fun cardDirectory(): File = File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")\n',
    STATES: '            .flatMap { base -> listOf("sstates", "savestates").map { File(base, it) } }\n',
    NATIVE: '''        Path::Combine(EmuFolders::DataRoot, "PCSX2-Android.ini");
Java_kr_co_iefriends_pcsx2_NativeApp_setSetting(JNIEnv *env, jclass clazz,
                                                 jstring p_section) {
        Host::SetBaseStringSettingValue(section.c_str(), key.c_str(), value.c_str());
}
''',
    CORE: '''	Savestates = LoadPathFromSettings(si, DataRoot, "Savestates", "sstates");
	MemoryCards = LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards");
''',
    GRADLE: '''val armsx2ApplicationId = providers.gradleProperty("armsx2.applicationId").orElse("com.armsx2")
        targetSdk = 37
        create("github") {
''',
    RELEASE_APK: '"$GRADLE" -p "$ROOT_DIR" :app:assembleGithubRelease \\\n\t-Parmsx2.versionName="$VN" \\\n',
    RELEASE_TARGETS: '\t\tVC="$VC" VN="$VN" "$HERE/build-release-apk.sh" "$out"\n',
    WORKFLOW: '      VN: ${{ inputs.version }}\n            gh api "repos/x/git/refs" -f ref="refs/tags/$VN" -f sha="$GITHUB_SHA"\n          tools/build-release-targets.sh "${{ matrix.target }}"\n',
}


PUSH = "the push of the settings into the INI at a game start no longer has"


def scanned(release="3.0.5", **changed):
    return armsx2.scan(DictTree({**FILES, **changed.get("files", {})}, release))


def edited(path, old, new):
    assert FILES[path].count(old) == 1
    return {"files": {path: FILES[path].replace(old, new)}}


def test_the_hotkeys_and_binds_are_keys_of_the_private_file():
    scan = scanned()
    keys = {key.key[0]: key for key in scan.facts.keys}
    assert set(keys) == {
        "pad.menu.keycode", "pad.menu.keycode.mod", "pad.fastforwardtoggle.keycode", "pad.fastforwardtoggle.keycode.mod",
        "pad.saveslot0.keycode", "pad.saveslot0.keycode.mod", "pad.map.dpad_up", "pad.map.cross", "pad.map.analog", "systemDir", "bios", "romsDirs",
    }
    assert keys["pad.menu.keycode.mod"] == Key(PREFS, ("pad.menu.keycode.mod",), "button", default="0", label="Menu / Pause")
    assert (keys["pad.map.cross"].default, keys["pad.map.dpad_up"].default, keys["pad.map.analog"].default) == ("96", "19", "0")
    assert (keys["systemDir"].type, keys["romsDirs"].type) == ("path", "string")
    assert scan.where[key_item(PREFS, ("pad.menu.keycode",))] == f"{MAPPINGS}:16"


def test_the_places_build_version_and_input():
    facts = scanned().facts
    grant = (Mover("picker", kept="grant"),)
    assert facts.places == {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", "shared_prefs/ARMSX2.xml"),)),
        "bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)),
        "data": Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=grant, marker="PCSX2-Android.ini"),
        "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=grant),
        "saves": Place("folder", purpose="saves", at=(Alternative("data", "memcards"),)),
        "states": Place("folder", purpose="states", at=(Alternative("data", "sstates"),)),
    }
    assert (facts.build, facts.version, facts.input, facts.systems) == (Build("com.armsx2", "github", 37), "3.0.5", Input("by_keycode", None), None)


def test_every_item_says_where_it_was_found():
    scan = scanned()
    items = {key_item(key.file, key.key) for key in scan.facts.keys} | {place_item(name) for name in scan.facts.places} | {"build", "version", "input"}
    assert set(scan.where) == items


def test_a_scan_that_isnt_told_its_release_is_a_scanner_problem():
    with pytest.raises(ScanError, match="names no version, and the scan wasn't told its release"):
        scanned(release=None)


@pytest.mark.parametrize(
    "old, new, message",
    [
        ('MENU("pad.menu.keycode", "Menu / Pause"),', 'MENU("pad.menu.keycode", R.string.menu),', r"ControllerMappings\.kt:16: not an entry of the hotkey list this scanner reads: MENU"),
        ('Action("cross", "Cross", ', 'Action("cross", label = "Cross", ', r"ControllerMappings\.kt:6: not an entry of the bind list this scanner reads: Action"),
        ('200, KeyEvent.KEYCODE_UNKNOWN),', '200, KeyEvent.KEYCODE_ASSIST),', r"ControllerMappings\.kt:8: analog's default is KEYCODE_ASSIST, whose number this scanner doesn't know"),
        ('MOD_SUFFIX = ".mod"', 'MOD_SUFFIX = ".held"', r"ControllerMappings\.kt: the hotkey list no longer has"),
        ('"Fast Forward (toggle)"', '"Fast Forward \\u0028toggle)"', r"ControllerMappings\.kt:19: not an entry of the hotkey list this scanner reads"),
        ('"pad.saveslot0.keycode"', '"pad.menu.keycode"', r"ControllerMappings\.kt:20: pad\.menu\.keycode is listed twice, first at .*ControllerMappings\.kt:16"),
        ('"cross", "Cross"', '"dpad_up", "Cross"', r"ControllerMappings\.kt:6: pad\.map\.dpad_up is listed twice, first at .*ControllerMappings\.kt:5"),
        ("KEYCODE_UNKNOWN),\n    )\n", "KEYCODE_UNKNOWN),\n    )\n        .plus(moreActions)\n", r"ControllerMappings\.kt:9: the bind list goes on after its last entry"),
        ('KEY_PREFIX = "pad.map."', 'KEY_PREFIX = "pad.bind."', r"ControllerMappings\.kt: the bind list no longer has"),
    ],
)
def test_a_changed_hotkey_or_bind_list_is_a_scanner_problem(old, new, message):
    with pytest.raises(ScanError, match=message):
        scanned(**edited(MAPPINGS, old, new))


def test_an_empty_list_and_one_that_never_ends_are_scanner_problems():
    start, rest = MAPPINGS_KT.split("    enum class SysHotkey", 1)
    header, body = rest.split("\n", 1)
    _entries, after = body.split("\n    }\n", 1)
    with pytest.raises(ScanError, match="the hotkey list is empty"):
        scanned(files={MAPPINGS: f"{start}    enum class SysHotkey{header}\n    }}\n{after}"})
    with pytest.raises(ScanError, match="the hotkey list never ends"):
        scanned(files={MAPPINGS: f"{start}{after}\n    enum class SysHotkey{header}\n        // nothing after this\n"})


@pytest.mark.parametrize(
    "path, old, new, message",
    [
        (RUNTIME, "            resolved.applyTo()\n", "", PUSH),
        (RUNTIME, "            resolved.applyTo()\n", "            // resolved.applyTo()\n", PUSH),
        (RUNTIME, "            resolved.applyTo()\n        }\n", "        }\n        fun onExport() {\n            resolved.applyTo()\n        }\n", PUSH),
        (CONFIG, "NativeApp.setSetting", "Store.set", PUSH),
        (NATIVE, "Host::SetBaseStringSettingValue", "Host::Drop", PUSH),
        (SETUP, "val folderPicker =", "val romPicker =", "the ROM folders' picker no longer has"),
        (SETUP_MODEL, 'putString("systemDir", selected)', 'putString("dataDir", selected)', "the data folder's pick no longer has"),
        (SETUP, "context.contentResolver.takePersistableUriPermission(u, FLAGS)", "keep(u)", "the data folder's picker no longer has"),
        (SETUP_MODEL, "context.contentResolver.takePersistableUriPermission(uri, FLAGS)", "keep(uri)", "a ROM folder's pick no longer has"),
        (CARDS, '"memcards"', '"cards"', "the memory card folder no longer has"),
        (CORE, '"sstates"', '"states"', "the save state folder no longer has"),
        (GRADLE, "targetSdk = 37", "targetSdk = libs.versions.target.get()", "no targetSdk this scanner reads"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            targetSdk = 36\n', "targetSdk is set somewhere this scanner doesn't read"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            applicationIdSuffix = ".gh"\n', "applicationIdSuffix is set somewhere this scanner doesn't read"),
        (RELEASE_APK, ":app:assembleGithubRelease", ":app:assemblePlayRelease", "the release build no longer has"),
        (WORKFLOW, 'ref="refs/tags/$VN"', 'ref="refs/tags/v$VN"', "the version name's way from the tag to the build no longer has"),
        (RELEASE_TARGETS, 'VN="$VN"', 'VN="$VN-x"', "the version name's way from the tag to the build no longer has"),
    ],
)
def test_a_fact_that_moved_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        scanned(**edited(path, old, new))


def test_the_named_files_are_fetched_in_one_go_before_any_is_read():
    calls = []

    class Recording(DictTree):
        def fetch(self, paths):
            calls.append((sorted(paths), len(self.reads)))

    armsx2.scan(Recording(FILES, "3.0.5"))
    assert calls[0] == (sorted(armsx2.FILES), 0) and len(calls) == 2  # then the sweep's own


def test_newest_is_the_packs_github_pick(tmp_path):
    def release(tag, date, prerelease=False):
        assets = [{"name": f"ARMSX2-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}]
        return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": assets}

    class Tags:
        root = tmp_path

        def tags(self, url):
            return {name: f"{name}-commit" for name in ("3.0.4", "3.0.5", "3.0.6", "nightly-20261220")}  # 3.0.6: tagged, not released

    entry = {"id": "com.armsx2", "name": "ARMSX2", "url": "https://github.com/ARMSX2/ARMSX2", "overrideSource": "GitHub",
             "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True, "sortMethodChoice": "date"})}
    pack = "https://example.invalid/obtainium-emulation-pack-v9.0.0.json"
    web = FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": pack}]}),
        pack: json.dumps({"apps": [entry]}),
        "https://api.github.com/repos/ARMSX2/ARMSX2/releases?per_page=100": json.dumps(
            [release("3.0.5", "2026-12-22T16:53:39Z"), release("nightly-20261220", "2026-12-23T00:00:00Z", prerelease=True), release("3.0.4", "2026-12-18T03:38:11Z")]
        ),
    })
    picked = armsx2.newest(Tags(), Http(transport=web), tmp_path / "packs")
    assert (picked.name, picked.ref, picked.commit) == ("3.0.5", "refs/tags/3.0.5", "3.0.5-commit")


def test_a_new_file_that_uses_the_apps_accessor_is_a_scanner_problem():
    new = PKG + "ui/NewThing.kt"
    with pytest.raises(ScanError, match=r"ui/NewThing\.kt:3 touches mainactivityruntime\.prefs, and the scanner neither parses it nor lists it as unread"):
        scanned(files={new: 'package com.armsx2.ui\n\nval on = MainActivityRuntime.prefs.getBoolean("new.thing", true)\n'})
    for line in ("import com.armsx2.runtime.MainActivityRuntime.Companion.prefs", "SharedPreferences own;", "MainActivityRuntime.Companion.getPrefs();", "RecentGamesAccess.prefs(this)"):
        with pytest.raises(ScanError, match=r"ui/NewThing\.kt:1 touches "):
            scanned(files={new: line + "\n"})
    scanned(files={new: "package com.armsx2.ui\n\nval on = true\n"})
    scanned(files={PKG.replace("/main/", "/play/") + "Play.kt": "MainActivityRuntime.prefs"})  # not in the release


def test_the_unread_list_names_each_file_once():
    paths = [entry.path for entry in SPEC.unread]
    assert len(paths) == len(set(paths)) == 81 and MAPPINGS in paths and RUNTIME in paths
```

- [ ] **Step 2: See it fail.** `uv run pytest -q tests/test_scan_armsx2.py`. Expected: `ImportError: cannot import name 'armsx2'`.

- [ ] **Step 3: The scanner.** Create `src/reap/scan/apps/armsx2.py`. The reasons in `unread` were checked against the preference keys each file reads and writes at `3.0.5`:

```python
"""ARMSX2's scanner: its hotkeys, controller binds and places, read from ARMSX2/ARMSX2's Kotlin, C++ and build files.

ARMSX2 (a PCSX2 fork) keeps its settings as one JSON string, `config.global`, in the private preferences file ARMSX2.xml,
and pushes them into PCSX2-Android.ini at every game start (Settings.applyTo). So the INI is not a place: a value written
there is undone. The scanner pins that push, because an ARMSX2 that stops doing it could take its settings by file.

Files read:

- input/ControllerMappings.kt: the 48 hotkeys (enum SysHotkey: a preferences key and a label, plus the ".mod" key for
  the button held with it) and the 25 controller binds (the actions list: an id under "pad.map.", a label and a default
  keycode). Every line of the two lists must be read, or the scan is a scanner problem;
- runtime/MainActivityRuntime.kt: the preferences file's name, the three folder keys, the default data folder, the fixed
  BIOS folder, and the push at a game start; config/Settings.kt and native-lib.cpp: where the push goes;
- ui/onboarding/: the data and ROM folder picks, each with its persistable grant;
- ui/memorycards/, ui/saves/ and pcsx2/Pcsx2Config.cpp: the memory card and save state folders. The core would take
  others from [Folders] in the INI, but the app's own screens read the folders under the data folder, so nothing moves
  these places but the data folder;
- app/build.gradle.kts, the two release scripts under tools/ and .github/workflows/release.yml: the build. The source
  names no version: the workflow passes the release's tag through both scripts as the version name, so the version is the
  release's name.

The release is the one the pack installs: ARMSX2's workflow tags a commit before it builds, and leaves a draft.

The sweep marks a file by the type's name, by MainActivityRuntime.prefs, the one accessor the app shares, or by
RecentGamesAccess.prefs. Every marked file is listed as unread with its reason, ControllerMappings.kt too, since only
its two lists are read.

A `//` comment never counts: a token or an entry that is commented out has gone.
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.android import Layout, Spec, Unread
from reap.scan.apps.cpp import find, strip_comment
from reap.scan.gitcache import GitCache
from reap.scan.models import KEYCODES
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/ARMSX2/ARMSX2.git"
PACK_ID = "com.armsx2"
FLAVOR = "github"
ROOT = "platforms/android/"
MAIN = ROOT + "app/src/main/java/"
PKG = MAIN + "com/armsx2/"
MAPPINGS = PKG + "input/ControllerMappings.kt"
RUNTIME = PKG + "runtime/MainActivityRuntime.kt"
CONFIG = PKG + "config/Settings.kt"
SETUP = PKG + "ui/onboarding/OnboardingScreen.kt"
SETUP_MODEL = PKG + "ui/onboarding/OnboardingViewModel.kt"
CARDS = PKG + "ui/memorycards/MemoryCardViewModel.kt"
STATES = PKG + "ui/saves/SaveCatalog.kt"
NATIVE = ROOT + "app/src/main/cpp/native-lib.cpp"
CORE = "pcsx2/Pcsx2Config.cpp"
GRADLE = ROOT + "app/build.gradle.kts"
RELEASE_APK = ROOT + "tools/build-release-apk.sh"
RELEASE_TARGETS = ROOT + "tools/build-release-targets.sh"
WORKFLOW = ".github/workflows/release.yml"
FILES = (MAPPINGS, RUNTIME, CONFIG, SETUP, SETUP_MODEL, CARDS, STATES, NATIVE, CORE, GRADLE, RELEASE_APK, RELEASE_TARGETS, WORKFLOW)
PREFS = "ARMSX2.xml"
INI = "PCSX2-Android.ini"

# A label with an escape or a template isn't read: it isn't the text the app shows.
_HOTKEY = re.compile(r'^\w+\("(?P<key>[\w.]+)", "(?P<label>[^"\\$]+)"\),$')
_ACTION = re.compile(r'^Action\("(?P<id>\w+)", "(?P<label>[^"\\$]+)", [\w.]+, KeyEvent\.KEYCODE_(?P<code>\w+)\),$')
_APP_ID = re.compile(r'gradleProperty\("armsx2\.applicationId"\)\.orElse\("([\w.]+)"\)')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)$")

# The sweep reads only `settings`: ARMSX2 has no preference screens.
LAYOUT = Layout(java=MAIN, main_screen="", screen_dirs=(), arrays="", strings="", values=(), settings=ROOT + "settings.gradle.kts")


def _unread(folder: str, *files: tuple[str, str]) -> tuple[Unread, ...]:
    return tuple(Unread(folder + path, why) for path, why in files)


SPEC = Spec(
    code_files=(),
    constants_from=(),
    secrets=frozenset(),
    built=("main", "github"),
    unbuilt=("androidTest", "play", "test", "testGithub"),
    markers=(
        "sharedpreferences",
        "mainactivityruntime.prefs",
        "mainactivityruntime.companion.prefs",  # an import of the accessor
        "mainactivityruntime.companion.getprefs",  # the same from Java
        "recentgamesaccess.prefs",
    ),
    unread=_unread(
        PKG,
        ("BackupManager.kt", "the backup zip: copies the preferences files whole, and names no key"),
        ("BatteryWatcher.kt", "battery and heat warnings"),
        ("BootIntro.kt", "the custom intro's name"),
        ("BootSplashActivity.kt", "the boot logo switch"),
        ("ControllerSkinStore.kt", "the active controller skin, global and per game"),
        ("CoverRegionIndex.kt", "the cover art's region"),
        ("CustomDriver.kt", "Turnip driver options"),
        ("DiscordPresence.kt", "Discord switches, and its sign-in tokens, which reap must never print"),
        ("DriverUpdateOffer.kt", "the last driver offer answered"),
        ("GameInfo.kt", "the library's layout, cover source, categories, English titles, custom names and hidden games"),
        ("LibraryMusic.kt", "the library's music"),
        ("MemoryCardBackup.kt", "the memory card backup switch"),
        ("MenuSfx.kt", "menu sounds"),
        ("OverlayRepo.kt", "moves two keys older versions used into config.global, and removes them"),
        ("PauseMusic.kt", "the pause menu's music"),
        ("PlayTime.kt", "play times and achievement counts per game"),
        ("RaLibrary.kt", "the RetroAchievements library's cache, user name and web key, which reap must never print"),
        ("RetroAchievementsHostOverrideReceiver.java", "a RetroAchievements host override, in a preferences file of its own"),
        ("SecondScreen.kt", "the second screen's panel"),
        ("SecondScreenTiles.kt", "the second screen's tiles"),
        ("Thermals.kt", "the temperature readout"),
        ("arcade/Arcade.kt", "removes arcadeBios, a key older versions used"),
        ("arcade/ArcadeControls.kt", "arcade binds, one key per arcade game"),
        ("arcade/ArcadeLibrary.kt", "when the arcade files were last read"),
        ("bugreport/BugReport.kt", "opens armsx2_bugreport, the bug reports' own preferences file"),
        ("bugreport/CrashMarker.kt", "the crash marker, in armsx2_bugreport"),
        ("bugreport/ReportCollector.kt", "reads two performance switches into a bug report"),
        ("bugreport/ReportHistory.kt", "the bug reports sent, in armsx2_bugreport"),
        ("config/AutoTuneStore.kt", "what auto-tune changed for each game"),
        ("config/ConfigStore.kt", "config.global, the settings in one JSON string; config.game.<serial>, a game's own; and what is left of older versions' keys"),
        ("data/library/GameLibraryRepository.kt", "the game library's cache and recent games"),
        ("data/library/RecentGamesAccess.kt", "which apps may read the recent games"),
        ("data/library/RecentGamesAccessActivity.kt", "asks whether an app may read the recent games"),
        ("data/library/RecentGamesContentProvider.kt", "shares the recent games with other apps"),
        ("i18n/I18n.kt", "the app's language"),
        ("input/AxisMapping.kt", "an axis map per controller, keyed by its descriptor"),
        ("input/ControllerMappings.kt", "read for its two lists; also holds stick, trigger, gyro, rumble and turbo keys, mapping profiles, and player 2's and per-game binds"),
        ("input/Lightgun.kt", "the light gun"),
        ("input/PadRouter.kt", "which controller plays which player"),
        ("input/UsbDevices.kt", "the emulated USB devices"),
        ("input/UsbRumble.kt", "taking a USB pad over for rumble"),
        ("memcard/MemcardCovers.kt", "memory card icons as covers"),
        ("memcard/OnlineIcons.kt", "the online icons' cache tags"),
        ("remoteplay/RemotePlayTouchPad.kt", "remote play's options, in the remoteplay preferences file"),
        ("runtime/AynClocks.kt", "underclocking on AYN and Retroid handhelds"),
        ("runtime/MainActivityRuntime.kt", "read for the file's name and the folder keys; also holds the setup state, and switches for autosave, fast-forward speed, performance, Back, exit and messages"),
        ("runtime/TvMode.kt", "TV mode"),
        ("ui/InGameOverlay.kt", "the on-screen display's mode"),
        ("ui/QuickMenuSide.kt", "the quick menu's side"),
        ("ui/ScreenPinning.kt", "blocking the Home button"),
        ("ui/UiScale.kt", "the interface's scale"),
        ("ui/achievements/AchievementsViewModel.kt", "the achievement sound"),
        ("ui/bios/BiosManagerViewModel.kt", "writes bios, a key the scanner lists"),
        ("ui/emulation/SessionOrder.kt", "the in-game menu's order"),
        ("ui/home/HomeViewModel.kt", "the library's layout"),
        ("ui/home/LibraryBackground.kt", "the library's background and which screensaver it shows"),
        ("ui/home/LibraryKeyboard.kt", "which keyboard the library uses"),
        ("ui/home/LibraryScreensaver.kt", "the library's screensaver"),
        ("ui/home/MemcardIconViewer.kt", "the icon viewer's bookmark"),
        ("ui/onboarding/OnboardingViewModel.kt", "writes systemDir and bios, keys the scanner lists, and removes biosDir, a key older versions used"),
        ("ui/ps2/Ps2Clock.kt", "PS2 mode's clock"),
        ("ui/ps2/Ps2Covers.kt", "PS2 mode's browser: its colour, icons or covers, and whether leaving asks first"),
        ("ui/ps2/Ps2Dvd.kt", "PS2 mode's DVD player"),
        ("ui/ps2/Ps2History.kt", "PS2 mode's play history"),
        ("ui/ps2/Ps2InGame.kt", "PS2 mode's in-game menu"),
        ("ui/ps2/Ps2Media.kt", "PS2 mode's media folders"),
        ("ui/ps2/Ps2Mode.kt", "PS2 mode's switch and aspect"),
        ("ui/ps2/Ps2Music.kt", "PS2 mode's music"),
        ("ui/ps2/Ps2Ui.kt", "PS2 mode's settings list"),
        ("ui/saves/SaveManagerViewModel.kt", "a title for each game's saves"),
        ("ui/saves/SaveStatePicker.kt", "the autosave switches"),
        ("ui/settings/AppTab.kt", "the switch that shares recent games"),
        ("ui/settings/HotkeysTab.kt", "two switches beside the hotkeys: Back opens the menu, and Close Game returns to the launcher"),
        ("ui/settings/OverlayTab.kt", "hotkey messages and the start-up notice"),
        ("ui/settings/PerformanceTab.kt", "two performance switches"),
        ("ui/textures/TextureManagerViewModel.kt", "the texture packs' size cache"),
        ("ui/theme/Theme.kt", "the theme, the boot logo, the toolbar, the library's search, recents and opacity, and the launcher's orientation"),
        ("ui/touch/TouchControls.kt", "the on-screen controls, and macros, each of which a controller button can also start (touch.macro.phys.<id>)"),
    )
    + _unread(MAIN, ("org/libsdl/app/HIDDeviceManager.java", "SDL's own file, hidapi: an id per USB or Bluetooth device"))
    + _unread(ROOT + "app/src/github/java/com/armsx2/", ("update/UpdaterEntry.kt", "the in-app updater"))
    + _unread(
        ROOT + "app/src/main/cpp/3rdparty/sdl3/android-project/app/src/main/java/",
        ("org/libsdl/app/HIDDeviceManager.java", "SDL's sample Android project, kept with its source and not built into the app"),
    ),
    beyond=(
        "ARMSX2.xml's other keys, among them config.global, the app's settings in one JSON string, and Discord and RetroAchievements sign-in data",
        "a new key in a file the sweep lists, and a file that reaches the preferences with none of the sweep's marks on one line: by another helper, or by the accessor written some other way",
        "setup's SD card choice, which moves the data folder to the card's own Android/data/com.armsx2/files with no picker and no grant, in systemDir alone",
        f"{INI}'s keys: the app writes its settings over them at every game start",
        "gamesettings/<serial>_<CRC>.ini, a game's settings, written from the preferences",
        "armsx2-settings.json, a copy of the settings, read only by an install that has none",
        "achievements.ini, which holds the RetroAchievements token",
        "inputprofiles/<name>.pad.json, saved controller maps",
        "[Folders] in the INI, which moves the core's memory cards and save states but not where the app's own screens look",
        "the BIOS images: any file name, recognised by their contents",
    ),
)
BEYOND = SPEC.beyond


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for com.armsx2, at its tag's commit. The pack is cached where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def scan(tree: Tree) -> Scan:
    tree.fetch(FILES)
    lines = {path: _lines(tree.read(path), path) for path in FILES}
    where: dict[str, str] = {}
    build, where["build"] = _build(lines)
    version, where["version"] = _version(tree.release, lines)
    places = _places(lines, where)
    keys = _hotkeys(lines[MAPPINGS], where) + _binds(lines[MAPPINGS], where) + _folder_keys(lines[RUNTIME], where)
    where["input"] = f"{MAPPINGS}:{find(lines[MAPPINGS], 'put(physical, action.targetKeyCode)', MAPPINGS, 'the bind lookup')}"
    _pins(lines)
    android.sweep(tree, SPEC, set(), set(), layout=LAYOUT)
    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys)), where)


def _lines(text: str, path: str) -> list[str]:
    """The file's lines, without // comments where the language has them, so nothing commented out is read."""
    lines = text.splitlines()
    if path.endswith((".kt", ".kts", ".cpp")):
        lines = [strip_comment(line).rstrip() if "//" in line else line.rstrip() for line in lines]
    return lines


# --- keys --------------------------------------------------------------------------------------------


def _entries(lines: list[str], opening: str, closing: str, pattern: re.Pattern[str], what: str) -> list[tuple[int, re.Match[str]]]:
    """Each entry of a list in ControllerMappings.kt, with its 1-based line: every line from `opening` to `closing` but
    the blank ones must match `pattern`, so a new shape of entry is a scanner problem, and so is a call on the list that
    follows it, which could add entries."""
    start = find(lines, opening, MAPPINGS, what)
    found = []
    for number, line in enumerate(lines[start:], start + 1):
        text = line.strip()
        if line == closing:
            if not found:
                raise ScanError(f"{MAPPINGS}:{start}: {what} is empty")
            if next((after.strip() for after in lines[number:] if after.strip()), "").startswith("."):
                raise ScanError(f"{MAPPINGS}:{number}: {what} goes on after its last entry, which this scanner doesn't read")
            return found
        if not text:
            continue
        match = pattern.match(text)
        if match is None:
            raise ScanError(f"{MAPPINGS}:{number}: not an entry of {what} this scanner reads: {text}")
        found.append((number, match))
    raise ScanError(f"{MAPPINGS}:{start}: {what} never ends")


def _key(where: dict[str, str], line: str, name: str, kind: str, default: str | None = None, label: str | None = None) -> Key:
    item = key_item(PREFS, (name,))
    if item in where:
        raise ScanError(f"{line}: {name} is listed twice, first at {where[item]}")
    where[item] = line
    return Key(PREFS, (name,), kind, default=default, label=label)


def _hotkeys(lines: list[str], where: dict[str, str]) -> list[Key]:
    """Two keys for each hotkey, both unbound (0) by default: its button, and the button held with it."""
    what = "the hotkey list"
    for token in (
        'private const val MOD_SUFFIX = ".mod"',
        "MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)",
        "MainActivityRuntime.prefs.getInt(h.prefKey + MOD_SUFFIX, KeyEvent.KEYCODE_UNKNOWN)",
    ):
        find(lines, token, MAPPINGS, what)
    return [
        _key(where, f"{MAPPINGS}:{number}", match["key"] + suffix, "button", "0", match["label"])
        for number, match in _entries(lines, "enum class SysHotkey(val prefKey: String, val label: String) {", "    }", _HOTKEY, what)
        for suffix in ("", ".mod")
    ]


def _binds(lines: list[str], where: dict[str, str]) -> list[Key]:
    """Player 1's binds, each the Android keycode of the button that sends it; 0 is unbound."""
    what = "the bind list"
    for token in ('private const val KEY_PREFIX = "pad.map."', "resolveInt(playerPrefix(player) + KEY_PREFIX + action.id, action.defaultPhysicalKeyCode)"):
        find(lines, token, MAPPINGS, what)
    keys = []
    for number, match in _entries(lines, "val actions = listOf(", "    )", _ACTION, what):
        code = match["code"]
        if code != "UNKNOWN" and code not in KEYCODES:
            raise ScanError(f"{MAPPINGS}:{number}: {match['id']}'s default is KEYCODE_{code}, whose number this scanner doesn't know")
        default = "0" if code == "UNKNOWN" else str(KEYCODES[code])
        keys.append(_key(where, f"{MAPPINGS}:{number}", "pad.map." + match["id"], "button", default, match["label"]))
    return keys


def _folder_keys(runtime: list[str], where: dict[str, str]) -> list[Key]:
    """The picked data folder and BIOS file, as paths, and the picked ROM folders, a JSON list of picker URIs."""
    return [
        _key(where, f"{RUNTIME}:{find(runtime, f'prefs.getString({chr(34)}{name}{chr(34)}, null)', RUNTIME, what)}", name, kind)
        for name, kind, what in (("systemDir", "path", "the data folder's key"), ("bios", "path", "the BIOS file's key"), ("romsDirs", "string", "the ROM folders' key"))
    ]


# --- places ------------------------------------------------------------------------------------------


def _within(lines: list[str], opening: str, tokens: tuple[str, ...], path: str, context: str) -> int:
    """The 1-based line of `opening`, a declaration whose body (to the line closing it at its own indent) holds every
    token."""
    start = find(lines, opening, path, context)
    first = lines[start - 1]
    indent = first[: len(first) - len(first.lstrip())]
    end = next((index for index in range(start, len(lines)) if lines[index].rstrip() == indent + "}"), None)
    if end is None:
        raise ScanError(f"{path}:{start}: {context} never ends")
    for token in tokens:
        find(lines[start:end], token, path, context)
    return start


def _places(lines: dict[str, list[str]], where: dict[str, str]) -> dict[str, Place]:
    runtime = lines[RUNTIME]
    grant = "contentResolver.takePersistableUriPermission("
    places: dict[str, Place] = {}

    def place(name: str, path: str, line: int, value: Place) -> None:
        places[name] = value
        where[place_item(name)] = f"{path}:{line}"

    place(PREFS, RUNTIME, find(runtime, 'getSharedPreferences("ARMSX2", MODE_PRIVATE)', RUNTIME, "the preferences file"),
          Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)))
    place("bios", RUNTIME, find(runtime, 'File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")', RUNTIME, "the BIOS folder"),
          Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)))
    # The default data folder, unless setup's "Custom folder" picked one: the picker, its grant, and systemDir.
    default = find(runtime, "context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath", RUNTIME, "the default data folder")
    find(runtime, "val chosen = systemDirPosix() ?: return internalDataRoot(context)", RUNTIME, "the data folder")
    _within(lines[SETUP], "val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree())",
            (grant, "?.let(viewModel::selectCustomStorage)"), SETUP, "the data folder's picker")
    find(lines[SETUP_MODEL], 'putString("systemDir", selected)', SETUP_MODEL, "the data folder's pick")
    place("data", RUNTIME, default, Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=(Mover("picker", kept="grant"),), marker=INI))
    find(lines[SETUP], "val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree())", SETUP, "the ROM folders' picker")
    picked = _within(lines[SETUP_MODEL], "fun addGameFolder(uri: Uri) {", (grant, "MainActivityRuntime.setRomsDirs(updated)"), SETUP_MODEL, "a ROM folder's pick")
    place("roms", SETUP_MODEL, picked, Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)))
    # The core's defaults and the app's own screens must agree on both folders.
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards")', CORE, "the memory card folder")
    cards = find(lines[CARDS], 'File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")', CARDS, "the memory card folder")
    place("saves", CARDS, cards, Place("folder", purpose="saves", at=(Alternative("data", "memcards"),)))
    find(lines[CORE], 'LoadPathFromSettings(si, DataRoot, "Savestates", "sstates")', CORE, "the save state folder")
    states = find(lines[STATES], 'listOf("sstates", "savestates").map { File(base, it) }', STATES, "the save state folder")
    place("states", STATES, states, Place("folder", purpose="states", at=(Alternative("data", "sstates"),)))
    return places


def _pins(lines: dict[str, list[str]]) -> None:
    """What makes PCSX2-Android.ini an output, not a place: a game start pushes the settings into it. Each token is
    looked for in the function that does the pushing, so the call moving elsewhere is noticed too."""
    context = "the push of the settings into the INI at a game start"
    _within(lines[RUNTIME], "private fun applyRendererPrefs() {", ("resolved.applyTo()",), RUNTIME, context)
    _within(lines[CONFIG], "private fun put(section: String, key: String, type: String, value: String) {",
            ("NativeApp.setSetting(section, key, type, value)",), CONFIG, context)
    _within(lines[NATIVE], "Java_kr_co_iefriends_pcsx2_NativeApp_setSetting(",
            ("Host::SetBaseStringSettingValue(section.c_str(), key.c_str(), value.c_str());",), NATIVE, context)
    find(lines[NATIVE], f'Path::Combine(EmuFolders::DataRoot, "{INI}");', NATIVE, context)


# --- build and version -------------------------------------------------------------------------------


def _build(lines: dict[str, list[str]]) -> tuple[Build, str]:
    gradle = lines[GRADLE]
    find(lines[RELEASE_APK], ":app:assembleGithubRelease", RELEASE_APK, "the release build")
    find(gradle, f'create("{FLAVOR}") {{', GRADLE, "the release's flavor")
    app_id = next((match[1] for line in gradle if (match := _APP_ID.search(line))), None)
    target = next(((number, int(match[1])) for number, line in enumerate(gradle, 1) if (match := _TARGET.match(line))), None)
    if app_id is None or target is None:
        raise ScanError(f"{GRADLE}: no {'application id' if app_id is None else 'targetSdk'} this scanner reads")
    for token, count in (("applicationIdSuffix", 0), ("targetSdk", 1)):  # a flavor or build type that changes either
        if sum(token in line for line in gradle) != count:
            raise ScanError(f"{GRADLE}: {token} is set somewhere this scanner doesn't read")
    return Build(app_id, FLAVOR, target[1]), f"{GRADLE}:{target[0]}"


def _version(release: str | None, lines: dict[str, list[str]]) -> tuple[str, str]:
    """The release's name: the workflow tags the version it is given, and the build takes it as the version name."""
    if release is None:
        raise ScanError("ARMSX2's source names no version, and the scan wasn't told its release")
    context = "the version name's way from the tag to the build"
    for path, token in (
        (WORKFLOW, "VN: ${{ inputs.version }}"),
        (WORKFLOW, 'ref="refs/tags/$VN"'),
        (WORKFLOW, 'tools/build-release-targets.sh "${{ matrix.target }}"'),
        (RELEASE_TARGETS, 'VC="$VC" VN="$VN" "$HERE/build-release-apk.sh" "$out"'),
    ):
        find(lines[path], token, path, context)
    return release, f"{RELEASE_APK}:{find(lines[RELEASE_APK], '-Parmsx2.versionName=' + chr(34) + '$VN' + chr(34), RELEASE_APK, context)}"
```

- [ ] **Step 4: Register it.** Apply:

```diff
diff --git c/src/reap/scan/apps/__init__.py i/src/reap/scan/apps/__init__.py
index 0b8c940..7d6c497 100644
--- c/src/reap/scan/apps/__init__.py
+++ i/src/reap/scan/apps/__init__.py
@@ -2,10 +2,11 @@
 
 Each scanner module has SOURCE (its repository), newest(cache) -> Release, and `scan(tree) -> Scan`, where
-`tree.read(path)` returns a file's text at the release's commit or raises ScanError and `tree.paths(prefix)`
-lists the commit's files; and `BEYOND`, the storage it knows it leaves alone. A Scan's `where` names the path and
+`tree.read(path)` returns a file's text at the release's commit or raises ScanError, `tree.paths(prefix)` lists the
+commit's files, `tree.fetch(paths)` brings many of them in one go before they're read, and `tree.release` is the
+release's name; and `BEYOND`, the storage it knows it leaves alone. A Scan's `where` names the path and
 line behind every item, for the report; the stored scan keeps none of it.
 """
 
-from reap.scan.apps import esde, melonds, ppsspp, retroarch, watermelonds
+from reap.scan.apps import armsx2, esde, melonds, ppsspp, retroarch, watermelonds
 
-SCANNERS = {"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds}
+SCANNERS = {"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds, "armsx2": armsx2}
```

- [ ] **Step 5: Both suites.** Expected: 1248 passed, 1 skipped on each Python.

- [ ] **Step 6: The real source (network; it reads the pack through GitHub's API).** `uv run reap-scan apps scan armsx2`. Expected at `3.0.5`: `armsx2 3.0.5 (c1bd6b2) against no stored scan`, then `No stored scan yet: 124 keys in 6 places. Accept to store them.` **A newer release** may show a new marked file as a scanner problem: read the file, add it to `unread` with its reason, update the count in `test_the_unread_list_names_each_file_once`, and say so in the task file. A problem of any other kind: stop and report it.

- [ ] **Step 7: Check the reasons.** Open ten of the files `unread` names, spread over the list, at the scanned release (`git -C var/sources/github.com/ARMSX2/ARMSX2 show <commit>:<path>`), and check each reason against the preference keys the file reads or writes. Fix a wrong one, and check ten more if you find one. Record which you read in the task file.

- [ ] **Step 7: Commit.** `ARMSX2's scanner: its hotkeys, binds and places, with a sweep that knows its accessor`

---

### Task 3: The stored scan, the mapping, and what `plan` says

**Files:**
- Create: `src/reap/data/apps/armsx2.yaml`, `src/reap/data/apps/armsx2.scan.json` (generated, never edited by hand)
- Modify: `docs/topics/scanning.md` (ARMSX2's own rows), `docs/topics/devices.md` (checks 19 to 24)
- Test: `tests/test_scan_armsx2.py` (one test added), `tests/test_armsx2_plan.py` (new)

**Interfaces:**
- Consumes: Task 2's scanner.
- Produces: the facts and the mapping the settings step reads; no Python interface.

- [ ] **Step 1: Docs.** Apply:

```diff
diff --git c/docs/topics/scanning.md i/docs/topics/scanning.md
index d9cdf65..3ad74c0 100644
--- c/docs/topics/scanning.md
+++ i/docs/topics/scanning.md
@@ -525,5 +525,5 @@ For each app:
 | where the APK comes from | the newest release is |
 |---|---|
-| a GitHub release in the app's own source repository (most apps) | the release the pack resolver picks ([pack.md](pack.md#resolving-an-entry-to-one-apk)), at its tag's commit: WatermelonDS's rule, since GitHub's prerelease flag, not the tag's name, tells its `0.8.0.rc3` release from its `0.7.0.rcN` prereleases. melonDS's rule takes the highest `N.N.N` tag instead, which `git` reads without the GitHub API; its `beta-`, `alpha-` and `nightly-release` tags don't fit |
+| a GitHub release in the app's own source repository (most apps) | the release the pack resolver picks ([pack.md](pack.md#resolving-an-entry-to-one-apk)), at its tag's commit: WatermelonDS's rule, since GitHub's prerelease flag, not the tag's name, tells its `0.8.0.rc3` release from its `0.7.0.rcN` prereleases. melonDS's rule takes the highest `N.N.N` tag instead, which `git` reads without the GitHub API; its `beta-`, `alpha-` and `nightly-release` tags don't fit. ARMSX2's rule is the pack's pick too: its workflow tags a commit before it builds, and leaves a draft for a person to publish |
 | a web page: RetroArch, Dolphin, PPSSPP, Eden | the release tag of the version the page offers. RetroArch's rule takes the highest `vN.N.N` tag, because the buildbot's stable folder builds each tagged release. PPSSPP's takes the highest `vN.N` or `vN.N.N` tag |
 | a builds-only repository: Vita3K's `Vita3K-builds` | the commit of `Vita3K/Vita3K` that the build names |
@@ -737,5 +737,5 @@ mapping wins, and the row is corrected from it. "Private" means adb can't write
 | Cemu | `settings.xml`, `controller0.xml` in `Android/data`, plus a private `appSettings.json` | split | writes `settings.xml` on exit |
 | Xendroid | TOML files in `Android/data`, plus private DataStore preferences | split | no hotkey keys |
-| ARMSX2 (PS2) | `PCSX2-Android.ini` in `Android/data`, plus private preferences | split | all-files access |
+| ARMSX2 (PS2) | private preferences (`ARMSX2.xml`): the settings in one JSON string, the hotkeys and the controller binds. `PCSX2-Android.ini`, in the data folder, is an output: the app writes its settings over it at every game start | private | all-files access; the data folder is `Android/data/com.armsx2/files`, or a folder picked in Android's folder picker during setup, which can be reopened; setup also offers the SD card's own `Android/data/com.armsx2/files`, a choice reap can't see; the BIOS folder is `bios` in `Android/data/com.armsx2/files` either way; memory cards in `memcards` and save states in `sstates` under the data folder; each pick of a ROM folder adds one; each hotkey takes one button or two, with no shared modifier. Scanned 2026-12-22 |
 | ARMSX3 (PS3) | `config.yml` in `Android/data`, plus private preferences | split | all-files access |
 | melonDS | two private SharedPreferences files (`me.magnum.melonds_preferences.xml`, `preferences-github.xml`); the ROM, saves, DS BIOS and DSi BIOS folders are each picked in Android's folder picker, kept in the grant table and in a key | private | no storage permission; saves beside a scanned ROM, else `Android/data`; the in-app backup is switched off at `2.0.1` with no adb trigger, so no app-import route; 8 hotkey actions in a private binds file, no modifier. Scanned 2026-10-16 |
diff --git c/docs/topics/devices.md i/docs/topics/devices.md
index 8c09159..526ffdd 100644
--- c/docs/topics/devices.md
+++ i/docs/topics/devices.md
@@ -157,4 +157,10 @@ ES-DE's gamelists, on the Nova.
 | 17 | RetroArch reads an override at the stored `library_name` | With `cores.snes9x.settings.controls.layout: nintendo`, `reap apply` creates `config/Snes9x/Snes9x.cfg`. Load an SNES game and check A is on the east button, then a game on another core and check it isn't ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)). | The folder RetroArch reads isn't the stored `library_name`, or the override isn't read: the core's `Spec` or RetroArch's place facts are fixed from the source, and accepted again ([scanning.md](scanning.md#cores)). |
 | 18 | ES-DE accepts a gamelist reap created | Enable a system whose wanted emulator isn't ES-DE's default (`sony_playstation` on DuckStation), let `reap apply` create its gamelist, and start ES-DE: no `<INVALID>` dialog at start, and the system's alternative-emulator menu shows the label reap wrote ([writing.md](writing.md#a-frontends-emulator-for-each-system)). | The form reap creates ([writing.md](writing.md#encoders-and-formats)) or the label rule is wrong, and is fixed from ES-DE's source. |
+| 19 | ARMSX2's menu paths and its two-button hotkeys | Follow `plan`'s by-hand lines for ARMSX2: Settings > Hotkeys lists each name as written, and holding Select then pressing R2 on Fast Forward (toggle) binds both and works in a game. | The `where` texts in `armsx2.yaml` are corrected; a trigger that can't be bound gets a note there. |
+| 20 | ARMSX2's default controls match `controls.layout: xbox` | On the RP5 in the `xbox` arrangement, with nothing changed in ARMSX2: Cross is the south button, Circle east, Square west, Triangle north. | The defaults the scan stores aren't what the app uses, or the model's facts are wrong. |
+| 21 | ARMSX2's picks are in the grant table | After its setup, `dumpsys activity permissions` lists the ROM folder under ARMSX2's uid, and the data folder where one was picked. | reap can't tell where either is: `plan` goes on listing the pick, and the places' `kept` changes. |
+| 22 | ARMSX2 takes `data_folder` | With `apps.armsx2.data_folder` set, setup's Custom folder accepts that folder, `PCSX2-Android.ini` appears in it, and the next `plan` lists no pick for it. | The marker or the mover is wrong. |
+| 23 | ARMSX2 reads a BIOS adb put in its folder | Copy a BIOS to `Android/data/com.armsx2/files/bios` with adb: the app's BIOS Location screen lists it, and a game starts with it chosen. | Placing system files can't reach ARMSX2 that way; setup's own BIOS pick is the route. |
+| 24 | ARMSX2's version name is its tag | `dumpsys package com.armsx2` gives `versionName=3.0.5` for release `3.0.5`. | `plan` notes a newer version on every run: the scanner's version rule changes. |
 
 ### Results
```

- [ ] **Step 2: The mapping.** Create `src/reap/data/apps/armsx2.yaml`. `accept` rewrites the `reviewed` line:

```yaml
# armsx2's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "3.0.5", "commit": "c1bd6b2a6f3f5d1f204aa04a06629ce9177d1fe1", "version": "3.0.5"}
first_run: {asks: pick, checked_on: "3.0.5"}
chords: {takes: true, checked_on: "3.0.5"}
settings:
  hotkeys.menu:         {route: by_hand, where: "Settings > Hotkeys: Menu / Pause"}
  hotkeys.save_state:   {route: by_hand, where: "Settings > Hotkeys: Quick Save State"}
  hotkeys.load_state:   {route: by_hand, where: "Settings > Hotkeys: Quick Load State"}
  hotkeys.fast_forward: {route: by_hand, where: "Settings > Hotkeys: Fast Forward (toggle)"}
  hotkeys.exit:         {route: by_hand, where: "Settings > Hotkeys: Close Game & Quit"}
  hotkeys.show_fps:     {route: by_hand, where: "Settings > Hotkeys: Cycle Perf Stats (OSD)"}
  controls.layout:      {route: by_hand, where: "Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle",
                         values: {xbox: "Cross on the south button, Circle east, Square west, Triangle north", nintendo: "Cross on the east button, Circle south, Square north, Triangle west"}}
```

- [ ] **Step 3: The failing tests.** Append to `tests/test_scan_armsx2.py`, and import `data_dir`, `load_mapping` and `load_stored` from `reap.appdata`:

```python
def test_the_stored_scan_holds_what_the_mapping_names():
    stored, mapping = load_stored(data_dir() / "apps", "armsx2"), load_mapping(data_dir() / "apps", "armsx2")
    names = [key.key[0] for key in stored.facts.keys]
    hotkeys = [name for name in names if name.endswith(".keycode")]
    assert len(hotkeys) == 48 and {f"{name}.mod" for name in hotkeys} == {name for name in names if name.endswith(".mod")}
    assert len([name for name in names if name.startswith("pad.map.")]) == 25 and len(names) == 48 * 2 + 25 + 3
    labels = {key.label for key in stored.facts.keys}
    named = [route.where.partition(": ")[2] for name, route in mapping.settings.items() if name.startswith("hotkeys.")]
    assert len(named) == 6 and set(named) <= labels
    assert {"Cross", "Circle", "Square", "Triangle"} <= labels
    assert not mapping.uses()  # every route is by hand
```

Create `tests/test_armsx2_plan.py`:

```python
"""What `reap plan` lists for ARMSX2: every setting by hand, the ROM folder to pick, and where the rest goes."""

from tests.test_settings_step import bench, install, nova_device, planned

ARMSX2 = "com.armsx2"
ALL_FILES = "android.permission.MANAGE_EXTERNAL_STORAGE"
OWN = "/storage/emulated/0/Android/data/com.armsx2/files"


def armsx2_bench(tmp_path, app="install: true"):
    dev = nova_device()
    dev.switch = "1"
    install(dev, ARMSX2, 37, "3.0.5", uid=10140)
    return bench(tmp_path, dev, [planned(tmp_path, "armsx2", ARMSX2, target_sdk=37, permissions=(ALL_FILES,))], config=f"apps: {{armsx2: {{{app}}}}}\n")


def test_a_first_plan_lists_each_hand_step_once(tmp_path):
    b = armsx2_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.lines == [
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.menu: Settings > Hotkeys: Menu / Pause = select + west",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.save_state: Settings > Hotkeys: Quick Save State = select + r1",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.load_state: Settings > Hotkeys: Quick Load State = select + l1",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.fast_forward: Settings > Hotkeys: Fast Forward (toggle) = select + r2",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.exit: Settings > Hotkeys: Close Game & Quit = select + start",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.show_fps: Settings > Hotkeys: Cycle Perf Stats (OSD) = select + north",
        f"  {'by hand':<16} {'armsx2':<14} controls.layout: Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle = Cross on the south button, Circle east, Square west, Triangle north",
        f"  {'pick':<16} {'armsx2':<14} pick /storage/emulated/0/ROMs as armsx2's roms folder",
    ]
    assert plan.notes == [
        f"armsx2 keeps its saves in {OWN}/memcards",
        f"armsx2 keeps its states in {OWN}/sstates",
        f"armsx2 expects its system files in {OWN}/bios",
    ]
    assert not plan.failed and not plan.problems
    b.step.apply(b.run, plan, b.earlier)
    assert b.step.plan(b.run, b.earlier).lines == []


def test_a_data_folder_is_a_pick_and_the_bios_folder_stays(tmp_path):
    b = armsx2_bench(tmp_path, "install: true, data_folder: Emulators/ARMSX2")
    plan = b.step.plan(b.run, b.earlier)
    assert f"  {'pick':<16} {'armsx2':<14} pick /storage/emulated/0/Emulators/ARMSX2 as armsx2's data folder" in plan.lines
    assert f"armsx2 expects its system files in {OWN}/bios" in plan.notes
```

- [ ] **Step 4: See them fail.** `uv run pytest -q tests/test_scan_armsx2.py tests/test_armsx2_plan.py`. Expected: they fail for want of a stored scan.

- [ ] **Step 5: Accept (network).** `uv run reap-scan apps accept armsx2`. Expected at `3.0.5`: `armsx2: accepted 3.0.5 (c1bd6b2): 124 keys in 6 places`. Then `uv run reap-scan apps scan armsx2 --reviewed`: `armsx2 3.0.5: reproduces the stored scan`. For a newer release, set `checked_on` in the mapping to it only after checking the hotkeys' labels in the new scan, and put its version in the test's `install` call.

- [ ] **Step 6: Read the stored scan end to end** against the design's excerpt: 6 places, 48 hotkeys with 2 keys each, 25 binds, 3 folder keys, no value of any setting, nothing secret.

- [ ] **Step 7: Both suites.** Expected: 1251 passed, 1 skipped on each Python.

- [ ] **Step 8: Commit.** `ARMSX2 joins the scanned apps: its stored scan, and every setting by hand`

---

### Task 4: Whole-branch review and hand-over

**Files:**
- Modify: `tasks/2026-12-22-armsx2-research.md` (Status, Progress), `tasks/backlog.md` (append only)

- [ ] **Step 1: A fresh reviewer reads the branch's diff against `main`** end to end, with the design beside it, and reports findings with file and line. Fix what is Critical or Important; give each fix a test.
- [ ] **Step 2: Both suites again,** and the three scans once more: `armsx2`, `melonds` and `watermelonds`, each with `--reviewed`.
- [ ] **Step 3: Check the orchestrator's sentences** in the task file ("Open / blocked") against what was built, and correct any that changed.
- [ ] **Step 4: Backlog.** One line for each leftover a task file or the review names.
- [ ] **Step 5: Commit,** and report the commit, both suites' counts, the review's findings and what became of each, and the backlog lines.

## After the merge

Checks 19 to 24 in `docs/topics/devices.md` are run on the RP5 with the user, in the orchestration thread. None is this thread's.

## Pre-flight

Run on 2026-12-22 by a fresh Opus subagent on a clean export of `main` at `77bbbd1`: Tasks 1 to 3 applied and ran as written, network steps included. It found nothing Critical, 3 Important and 10 Minor; all are fixed in the code above or recorded. The findings and what became of each are in `tasks/2026-12-22-armsx2-research.md`.
