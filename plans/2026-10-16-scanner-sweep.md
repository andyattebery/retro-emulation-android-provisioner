# Scanner Sweep Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task and per review, on branch `scanner-sweep` created from `main` (at or after `eb781b9`) in a worktree
> (superpowers:using-git-worktrees), with a read-only pre-flight subagent applying Tasks 1–3 in a scratch copy
> before Task 1, as the last three scanner plans were run (`tasks/2026-10-16-watermelonds-scanner-run.md` has the
> worktree mechanics: the SDD workspace and briefs made by hand, one plain command per call, review packages as
> three `git log/diff` redirects, task files added by name). Steps use checkbox (`- [ ]`) syntax for tracking.
>
> - **Task 4 needs the network** (it re-accepts WatermelonDS, and melonDS if Task 3 changed its scan). Tasks 1–3
>   run on made-up trees and local git repositories only.
> - **The pre-flight's offline runs** use the two clones the research left, both read-only: melonDS `2.0.1` at
>   `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/f8ade4b3-5759-4f57-8289-30cce31a0062/scratchpad/melonds/src/melonDS-android/`
>   and WatermelonDS `0.8.0.rc2` at
>   `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/c8f1a7df-622a-499d-aa26-24af8723b12d/scratchpad/watermelonds/src/WatermelonDS/`
>   (if either is gone, clone shallow at the tag: `https://github.com/rafaelvcaetano/melonDS-android.git` at
>   `2.0.1`, `https://github.com/SapphireRhodonite/WatermelonDS.git` at `0.8.0.rc2`). The pre-flight's first
>   measurement is melonDS's `app/src/main/java/me/magnum/melonds/impl/SettingsBackupManager.kt` at `2.0.1`:
>   whether it names any key by a literal or a constant outside a loop over data (Task 3 Step 1 says what each
>   answer changes).
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` that isn't committed on the
>   branch to the main checkout, then ask the user before removing it.
> - **Each implementer adds its own task file** (`tasks/2026-10-16-scanner-sweep-task-<N>-<slug>.md`) to its commit
>   by name, never `tasks/` as a whole.

**Goal:** An Android scanner fails loud when a release adds a file that touches SharedPreferences and the
scanner neither parses it nor lists it as unread with a reason, and every scanner states what it knows it
doesn't read.

**Architecture:** Scanners read from a `Tree` (`read`, `paths`, the set of paths read) instead of a bare `read`
function; the git-backed tree lists a commit's paths with `ls-tree` and, on the first listing, fetches the
commit's files in one go so a sweep reads from disk. The Android readers gain a sweep that runs after the
readers: the modules `settings.gradle.kts` includes, each module's source sets classified built or unbuilt by
the `Spec`, every Kotlin and Java file in a built set checked for the marker `sharedpreferences` (any case), and
every marked file required to be parsed or listed as `Unread(path, why)`. Every scanner module carries `BEYOND`,
the storage it knows it leaves alone, and a registry test requires it. No schema change: nothing in the stored
scan moves except the keys the receiver adds.

**Tech Stack:** Python ≥3.11, the `git` executable (maintainers only; `git fetch --refetch` needs git ≥ 2.36),
pytest.

**Spec:** `docs/spec.md` "Maintenance" (what a scanner promises) and feature 13; `docs/topics/scanning.md`
"Keeping up with releases" (the sweep) and "Building or fixing a scanner" (state what the scanner doesn't read).
The decisions behind the shape: `plans/2026-10-16-scanner-coverage-design.md`, rescoped by the user on
2026-10-16 (no stored `coverage` block, no `format` bump, explicit paths instead of globs; the record is
`tasks/2026-10-16-scanner-coverage.md`).

**Prerequisite:** `main` at or after `eb781b9` (WatermelonDS merged; the Maintenance section in the spec; suite
710 passed, 1 skipped on 3.13 and 3.11). Call that count **B**.

**Not in this plan:** the nightly run and its issues (plan 3); a stored `coverage` block; a marker for DataStore
(the first app that uses it); the DI-wiring pin (the three `*Module.kt` files stay unread, with that reason);
parsing screen fragments (unread, with their reason).

## Global Constraints

- **Docs first** (project CLAUDE.md): `docs/architecture.md` stays true for the code each task adds; `docs/`
  states current facts only. The spec's Status paragraph says the sweep is built once it is (Task 4).
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`): `reap.scan.tree` is a
  module inside the `reap.scan` unit (layer 3) and imports `reap.errors` and `reap.scan.gitcache` only.
- **Stored scans don't change by accident:** RetroArch's, ES-DE's and PPSSPP's reproduce byte for byte after
  every task (`uv run python -m reap.scan apps scan <app> --reviewed` is network; the offline check is their
  test suites plus Task 1's unchanged `scan` bodies). melonDS's reproduces byte for byte unless Task 3's Step 1
  branch adds `SettingsBackupManager.kt` as a code file, in which case the pre-flight's measured count is the
  expectation and Task 4 re-accepts it. WatermelonDS's changes by exactly the receiver's keys (Task 3) and is
  re-accepted in Task 4.
- **Closed schema, `format` 5:** nothing in `reap.appdata` changes.
- **Never a key missed silently:** a marked file the `Spec` neither parses nor lists is a scanner problem naming
  the file; a source set or module the `Spec` names neither as built nor as unbuilt is a scanner problem; an
  `unread` entry is one path, never a pattern.
- **`--reviewed` keeps working across a `Spec` change:** an `unread` path absent from the commit is ignored, not
  an error (Task 2's test pins it).
- **A sweep reads from disk:** the git tree fetches the commit's files once, on its first `paths()`; a second
  `paths()` or a scan of an already-fetched commit runs no fetch (Task 1's tests pin it).
- **No network in tests:** made-up trees (`DictTree`) and local git repositories (`tests/test_scan_git.py`'s
  `upstream` fixture) only.
- **Python:** `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` after every task.
- **Git:** work on branch `scanner-sweep`, not `main`. Each implementer subagent commits its own work on that
  branch without asking; the user's standing words for this repo: "sub agents should commit on their own in
  this repo and don't prompt me". Quote them in each implementer's brief. Short messages, no trailers. Merging
  into `main`, pushing, or opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **The sweep is noisy on a real release.** A marker that matches a file the design didn't count makes every
   scan a scanner problem. Pinned by the pre-flight's offline runs of both scanners on the clones (quiet on both,
   with the `Spec`s Task 3 writes) and by Task 4's real runs.
2. **A new file slides through.** Tests in Task 2: `test_a_marked_file_the_spec_neither_parses_nor_lists_is_a_scanner_problem`,
   `test_the_marker_matches_an_accessor_in_any_case`; Task 3: `test_a_new_class_touching_preferences_is_a_scanner_problem`
   on each app's made-up tree.
3. **A release adds a source set or a module.** Tests in Task 2: `test_a_source_set_the_spec_doesnt_name_is_a_scanner_problem`,
   `test_every_included_module_is_swept`.
4. **`--reviewed` breaks on a `Spec` written for a newer release.** Test in Task 2:
   `test_an_unread_path_the_commit_lacks_is_ignored`.
5. **The one-go fetch runs every scan, or never.** Tests in Task 1: `test_fetch_files_brings_the_missing_blobs_once`
   (git) and `test_a_git_tree_fetches_the_files_on_its_first_listing_only` (`GitTree` over a counting fake).

---

### Task 1: `Tree`: what a scanner reads from; the cache lists and fetches files

**Files:**
- Create: `src/reap/scan/tree.py`
- Modify: `src/reap/scan/gitcache.py` (`paths`, `fetch_files`)
- Modify: `src/reap/scan/cli.py` (`_reader` becomes a `GitTree`; `_run_scanner` takes the release)
- Modify: `src/reap/scan/apps/__init__.py` (docstring), `retroarch.py`, `esde.py`, `ppsspp.py`, `melonds.py`,
  `watermelonds.py`, `android.py` (`scan` takes a `Tree`)
- Modify: `tests/test_scan_retroarch.py`, `test_scan_esde.py`, `test_scan_ppsspp.py`, `test_scan_melonds.py`,
  `test_scan_watermelonds.py`, `test_scan_android.py` (their `tree()` helpers return a `DictTree`),
  `tests/test_scan_cli.py` (the fake cache and scanner), `tests/test_scan_git.py`
- Create: `tests/test_scan_tree.py`
- Modify: `docs/architecture.md` (a `scan/tree.py` Modules row), `docs/topics/scanning.md` ("The app scan" step 2)
- Create: `tasks/2026-10-16-scanner-sweep-task-1-tree.md`

**Interfaces:**
- Produces, in `reap.scan.tree`:
  - `class Tree`: `read(path: str) -> str` (ScanError `f"{path} isn't in the source"` when missing),
    `paths(prefix: str = "") -> list[str]` (sorted, every file path under `prefix` at the commit), `reads: set[str]`
    (every path `read` was called with), and `__call__(path) -> str` delegating to `read`, so the readers that
    take a `read` function accept a `Tree`;
  - `class DictTree(Tree)`: `DictTree(files: Mapping[str, str])`;
  - `class GitTree(Tree)`: `GitTree(cache, url: str, ref: str, commit: str)`; `read` caches each file's text;
    `paths` calls `cache.fetch_files(url, ref, commit)` once, then `cache.paths(url, commit, prefix)`.
- Produces, in `GitCache`: `paths(url, commit, prefix="") -> list[str]`; `fetch_files(url, ref, commit) -> None`.
- Changes every scanner's `scan` to `scan(tree: Tree) -> Scan`; `android.scan(spec, tree)`.
- Consumed by Task 2 (the sweep calls `tree.paths` and `tree.read`) and Task 3.

- [ ] **Step 1: Write the failing tests for `Tree`**

Create `tests/test_scan_tree.py`:

```python
import pytest

from reap.errors import ScanError
from reap.scan.tree import DictTree, GitTree

FILES = {"app/src/main/A.kt": "class A", "app/src/main/B.java": "class B {}", "common/src/main/C.kt": "object C"}


def test_a_dict_tree_reads_lists_and_remembers():
    tree = DictTree(FILES)
    assert tree.read("app/src/main/A.kt") == "class A"
    assert tree("common/src/main/C.kt") == "object C"
    assert tree.paths() == ["app/src/main/A.kt", "app/src/main/B.java", "common/src/main/C.kt"]
    assert tree.paths("app/src/") == ["app/src/main/A.kt", "app/src/main/B.java"]
    assert tree.reads == {"app/src/main/A.kt", "common/src/main/C.kt"}
    with pytest.raises(ScanError, match="app/src/main/D.kt isn't in the source"):
        tree.read("app/src/main/D.kt")


class CountingCache:
    def __init__(self):
        self.fetches = 0
        self.reads = []

    def fetch_files(self, url, ref, commit):
        self.fetches += 1

    def paths(self, url, commit, prefix=""):
        return [path for path in sorted(FILES) if path.startswith(prefix)]

    def read(self, url, commit, path):
        self.reads.append(path)
        return FILES.get(path)


def test_a_git_tree_fetches_the_files_on_its_first_listing_only():
    cache = CountingCache()
    tree = GitTree(cache, "https://example.invalid/app.git", "refs/tags/v1", "abc")
    assert tree.read("app/src/main/A.kt") == "class A" and cache.fetches == 0
    assert tree.paths("common/") == ["common/src/main/C.kt"] and cache.fetches == 1
    assert tree.paths() == sorted(FILES) and cache.fetches == 1


def test_a_git_tree_reads_each_file_once_and_names_a_missing_one():
    cache = CountingCache()
    tree = GitTree(cache, "https://example.invalid/app.git", "refs/tags/v1", "abc")
    assert tree.read("app/src/main/B.java") == tree.read("app/src/main/B.java")
    assert cache.reads == ["app/src/main/B.java"]
    with pytest.raises(ScanError, match=r"nope\.kt isn't in https://example\.invalid/app\.git at abc"):
        tree.read("nope.kt")
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_tree.py`
Expected: an ImportError at collection (`reap.scan.tree` doesn't exist).

- [ ] **Step 3: Write `src/reap/scan/tree.py`**

```python
"""What a scanner reads from: a file by path, the paths under a prefix, and the record of what it read
(docs/topics/scanning.md#the-app-scan). The git-backed tree fetches a commit's files in one go the first time a
scanner lists paths, because a sweep reads hundreds of files and the blob-less cache downloads one per read."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from reap.errors import ScanError


class Tree:
    """A Tree is callable so the readers, which take a `read` function, accept it."""

    def __init__(self) -> None:
        self.reads: set[str] = set()

    def read(self, path: str) -> str:
        raise NotImplementedError

    def paths(self, prefix: str = "") -> list[str]:
        raise NotImplementedError

    def __call__(self, path: str) -> str:
        return self.read(path)


class DictTree(Tree):
    """A made-up tree for tests: a mapping of path to text."""

    def __init__(self, files: Mapping[str, str]) -> None:
        super().__init__()
        self._files = dict(files)

    def read(self, path: str) -> str:
        if path not in self._files:
            raise ScanError(f"{path} isn't in the source")
        self.reads.add(path)
        return self._files[path]

    def paths(self, prefix: str = "") -> list[str]:
        return sorted(path for path in self._files if path.startswith(prefix))


class GitTree(Tree):
    """A commit of a source repository in the git cache. Each file is read once; the first `paths` fetches
    the commit's files in one go."""

    def __init__(self, cache: Any, url: str, ref: str, commit: str) -> None:
        super().__init__()
        self._cache, self._url, self._ref, self._commit = cache, url, ref, commit
        self._texts: dict[str, str] = {}
        self._fetched = False

    def read(self, path: str) -> str:
        if path not in self._texts:
            text = self._cache.read(self._url, self._commit, path)
            if text is None:
                raise ScanError(f"{path} isn't in {self._url} at {self._commit[:7]}")
            self._texts[path] = text
        self.reads.add(path)
        return self._texts[path]

    def paths(self, prefix: str = "") -> list[str]:
        if not self._fetched:
            self._cache.fetch_files(self._url, self._ref, self._commit)
            self._fetched = True
        return self._cache.paths(self._url, self._commit, prefix)
```

- [ ] **Step 4: Run the tree tests**

Run: `uv run pytest -q tests/test_scan_tree.py`
Expected: 3 passed.

- [ ] **Step 5: Write the failing git-cache tests**

Append to `tests/test_scan_git.py` (the `upstream` fixture and `_git` helper are there):

```python
def test_paths_lists_the_files_under_a_prefix_at_a_commit(tmp_path, upstream):
    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache")
    commit = _git(upstream, "rev-parse", "v1.10.0")
    cache.fetch(url, "refs/tags/v1.10.0", commit)
    assert cache.paths(url, commit) == ["a.txt", "dir/b.txt"]
    assert cache.paths(url, commit, "dir/") == ["dir/b.txt"]
    assert cache.paths(url, commit, "nothing/") == []


def test_fetch_files_brings_the_missing_blobs_once(tmp_path, upstream):
    url = upstream.as_uri()
    fetches = []

    def run(args, **kwargs):
        if args[1:3] == ["fetch", "--quiet"]:
            fetches.append(args)
        return subprocess.run(args, **kwargs)

    cache = GitCache(tmp_path / "cache", run=run)
    commit = _git(upstream, "rev-parse", "v1.10.0")
    cache.fetch(url, "refs/tags/v1.10.0", commit)
    repo = cache.repo_dir(url)
    assert _git(repo, "rev-list", "--objects", "--missing=print", commit).count("?") == 2  # a.txt and dir/b.txt
    cache.fetch_files(url, "refs/tags/v1.10.0", commit)
    assert "?" not in _git(repo, "rev-list", "--objects", "--missing=print", commit)
    assert len(fetches) == 2 and "--refetch" in fetches[1]
    cache.fetch_files(url, "refs/tags/v1.10.0", commit)
    assert len(fetches) == 2  # nothing missing: no fetch
```

- [ ] **Step 6: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_git.py`
Expected: the two new tests fail with `AttributeError: 'GitCache' object has no attribute 'paths'` / `fetch_files`.

- [ ] **Step 7: Add `paths` and `fetch_files` to `GitCache`**

In `src/reap/scan/gitcache.py`, after `read`:

```python
    def paths(self, url: str, commit: str, prefix: str = "") -> list[str]:
        """Every file path under `prefix` at `commit`, sorted. The trees are in the cache without the files."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            raise ScanError(f"{url} hasn't been fetched, so there's nothing to list")
        args = ["ls-tree", "-r", "-z", "--name-only", commit] + (["--", prefix] if prefix else [])
        return sorted(name for name in self._git(*args, cwd=repo).split("\0") if name and name.startswith(prefix))

    def fetch_files(self, url: str, ref: str, commit: str) -> None:
        """The files of `commit`, fetched in one go for a scanner that reads hundreds of them. Nothing is
        fetched when no file is missing. Git 2.36 or later (`--refetch`)."""
        repo = self.repo_dir(url)
        missing = self._git("rev-list", "--objects", "--missing=print", commit, cwd=repo)
        if not any(line.startswith("?") for line in missing.splitlines()):
            return
        self._git("fetch", "--quiet", "--refetch", "--depth", "1", "--no-tags", url, f"+{ref}:{ref}", cwd=repo)
```

(`ls-tree -r --name-only` lists blobs only; the `startswith` filter keeps a prefix such as `dir/` from matching a
sibling named `dir2/`.) Update the module docstring's last sentence: a scanner that sweeps fetches the commit's
files in one go instead.

- [ ] **Step 8: Run the git tests**

Run: `uv run pytest -q tests/test_scan_git.py`
Expected: all pass (the fixture's `upstream` repository allows filters, so `--refetch` works against it).

- [ ] **Step 9: Every scanner reads from a `Tree`**

- `src/reap/scan/apps/retroarch.py`, `esde.py`, `ppsspp.py`: `def scan(tree: Tree) -> Scan:` with `read = tree.read`
  as the first line of the body; the rest of each body is unchanged (it calls `read(...)`). Import
  `from reap.scan.tree import Tree`; drop `Callable` from the typing import where it is now unused.
- `src/reap/scan/apps/android.py`: `def scan(spec: Spec, tree: Tree) -> Scan:` with `read = tree.read` first;
  unchanged otherwise; import `Tree` from `reap.scan.tree`. (Task 2 uses `tree` for the sweep.)
- `melonds.py`, `watermelonds.py`: `def scan(tree: Tree) -> Scan: return android.scan(SPEC, tree)`.
- `src/reap/scan/apps/__init__.py` docstring: "`scan(tree) -> Scan`, where `tree.read(path)` returns a file's
  text at the release's commit or raises ScanError and `tree.paths(prefix)` lists the commit's files".
- `src/reap/scan/cli.py`: delete `_reader`; `_run_scanner(name, scanner, cache, release, commit)` builds
  `GitTree(cache, scanner.SOURCE, release.ref, commit)` and calls `scanner.scan(tree)`; its three callers pass
  `release` (the `--reviewed` path has it as `release` too). Import `GitTree` from `reap.scan.tree`.
- Test helpers: in `tests/test_scan_retroarch.py`, `test_scan_esde.py`, `test_scan_ppsspp.py`, `test_scan_melonds.py`,
  `test_scan_watermelonds.py` and `test_scan_android.py`, each `tree(...)` helper returns `DictTree(files)` instead
  of a closure (the messages the closures raised are the `DictTree` one, `"<path> isn't in the source"`; a test
  that matched an old message — grep `is missing"`, `isn't in the source at this commit`, `: no such file` in those
  files — matches the new one).
- `tests/test_scan_cli.py`: `FakeCache` gains `paths(self, url, commit, prefix="")` (the release's file names
  under the prefix, sorted) and `fetch_files(self, url, ref, commit)` (a no-op); `scan_settings_txt(tree)` reads
  with `tree.read`.

- [ ] **Step 10: Run the scanner and CLI tests**

Run: `uv run pytest -q tests/test_scan_retroarch.py tests/test_scan_esde.py tests/test_scan_ppsspp.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_android.py tests/test_scan_cli.py tests/test_architecture.py`
Expected: all pass, the same counts as before this task (no scanner behaviour changed).

- [ ] **Step 11: Docs**

`docs/architecture.md`, Modules table, after the `scan/gitcache.py, scan/release.py` row:

``| `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, the paths read), `DictTree` for tests, `GitTree` over the cache, which fetches a commit's files in one go on the first `paths` | [scanning.md](topics/scanning.md#the-app-scan) |``

`docs/topics/scanning.md`, "The app scan" step 2, the bullet "Only the files a scanner reads are downloaded, each
when it's first read." becomes "Only the files a scanner reads are downloaded, each when it's first read; a
scanner that sweeps the tree ([Keeping up with releases](#keeping-up-with-releases)) fetches the commit's files
in one go instead (a few megabytes)."

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [ ] **Step 12: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-1-tree.md` (the repo's task-file shape; stamps from
`date "+%Y-%m-%d %H:%M %Z"`). Run `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`: B + 5
passed, 1 skipped.

```bash
git add src/reap/scan/tree.py src/reap/scan/gitcache.py src/reap/scan/cli.py src/reap/scan/apps/__init__.py src/reap/scan/apps/retroarch.py src/reap/scan/apps/esde.py src/reap/scan/apps/ppsspp.py src/reap/scan/apps/melonds.py src/reap/scan/apps/watermelonds.py src/reap/scan/apps/android.py tests/test_scan_tree.py tests/test_scan_git.py tests/test_scan_cli.py tests/test_scan_retroarch.py tests/test_scan_esde.py tests/test_scan_ppsspp.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_android.py docs/architecture.md docs/topics/scanning.md tasks/2026-10-16-scanner-sweep-task-1-tree.md
git commit -m "refactor: scanners read from a Tree; the cache lists a commit's paths and fetches its files in one go"
```

---

### Task 2: The sweep in the Android readers; `BEYOND` on every scanner

**Files:**
- Modify: `src/reap/scan/apps/android.py` (`Unread`, `Spec` fields, `sweep`, `_STRING_CONST`, `scan`)
- Modify: `src/reap/scan/apps/retroarch.py`, `esde.py`, `ppsspp.py` (`BEYOND`), `melonds.py`, `watermelonds.py`
  (`BEYOND = SPEC.beyond`, with placeholder `Spec` fields that Task 3 fills), `apps/__init__.py` (docstring)
- Modify: `tests/test_scan_android.py`
- Create: `tests/test_scan_apps.py` (the registry test)
- Create: `tasks/2026-10-16-scanner-sweep-task-2-sweep.md`

**Interfaces:**
- Produces, in `reap.scan.apps.android`:
  - `Unread(path: str, why: str)` (frozen dataclass);
  - `Spec` gains `built: tuple[str, ...]`, `unbuilt: tuple[str, ...]`, `markers: tuple[str, ...]`,
    `unread: tuple[Unread, ...]`, `beyond: tuple[str, ...]` (all with default `()`, so Task 2's tests build a
    `Spec` without them and Task 3 fills them; a `Spec` with `markers` and no `built` is a ValueError);
  - `SETTINGS = "settings.gradle.kts"`, `_INCLUDE = re.compile(r'include\(\s*"?:([\w-]+)"?\s*\)')`;
  - `sweep(tree, spec, parsed: set[str]) -> None`: raises ScanError on a marked file the `Spec` neither parses
    nor lists, on a set it names neither way, on a missing `settings.gradle.kts`; returns nothing otherwise;
  - `scan` calls `sweep` when `spec.markers` is non-empty, with `parsed` = the code files' paths, the editors,
    the named-file modules and `APP_MODULE`;
  - `_STRING_CONST` matches a value on the line after `=`.
- Produces, on every scanner module: `BEYOND: tuple[str, ...]`, non-empty.
- Consumed by Task 3 (the two `Spec`s) and the registry test.

- [ ] **Step 1: Write the failing reader tests**

Append to `tests/test_scan_android.py` (its `tree(files)` returns a `DictTree` after Task 1; `spec(...)` builds a
`Spec`; extend `spec()` to pass through `built=()`, `unbuilt=()`, `markers=()`, `unread=()`, `beyond=()`):

```python
from reap.scan.apps.android import Unread

SETTINGS_KTS = 'rootProject.name = "Example"\ninclude(":app")\ninclude(":common")\n'
REPO_KT = """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    fun enabled(): Boolean = preferences.getBoolean("flag", false)
}
"""
OTHER_KT = """\
package me.magnum.melonds.other

class Other(private val entryPoint: EntryPoint) {
    fun check() = entryPoint.sharedPreferences().getBoolean("other_flag", false)
}
"""
PLAIN_KT = "package me.magnum.melonds.other\n\nclass Plain {\n    fun nothing() = 1\n}\n"
OTHER = PKG + "other/Other.kt"
PLAIN = PKG + "other/Plain.kt"
COMMON = "common/src/main/java/me/magnum/common/Util.kt"
DEBUG = "app/src/debug/java/me/magnum/melonds/debug/Tool.kt"
SETS = dict(built=("main",), unbuilt=("debug", "test"), markers=("sharedpreferences",))


def swept(files, unread=(), **sets):
    code = (CodeFile(REPO),)
    android.sweep(tree({android.SETTINGS: SETTINGS_KTS, REPO: REPO_KT, **files}), spec(code, unread=unread, **{**SETS, **sets}), {REPO})


def test_a_parsed_file_and_an_unmarked_file_need_no_entry():
    swept({PLAIN: PLAIN_KT, COMMON: "object Util\n"})


def test_a_marked_file_the_spec_neither_parses_nor_lists_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"other/Other\.kt touches SharedPreferences, and the scanner neither parses it nor lists it as unread"):
        swept({OTHER: OTHER_KT})
    swept({OTHER: OTHER_KT}, unread=(Unread(OTHER, "a test double"),))


def test_the_marker_matches_an_accessor_in_any_case():
    files = {OTHER: OTHER_KT.replace("sharedPreferences()", "SHAREDPREFERENCES()")}
    with pytest.raises(ScanError, match="touches SharedPreferences"):
        swept(files)


def test_an_unbuilt_set_is_not_swept():
    swept({DEBUG: OTHER_KT})


def test_a_source_set_the_spec_doesnt_name_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"app/src/nightly is a source set this scanner names neither as built nor as unbuilt"):
        swept({"app/src/nightly/java/me/magnum/melonds/N.kt": PLAIN_KT})


def test_every_included_module_is_swept():
    with pytest.raises(ScanError, match=r"common/src/main/java/me/magnum/common/Util\.kt touches SharedPreferences"):
        swept({COMMON: OTHER_KT})
    with pytest.raises(ScanError, match=r"settings\.gradle\.kts isn't in the source"):
        android.sweep(tree({REPO: REPO_KT}), spec((CodeFile(REPO),), **SETS), {REPO})


def test_an_unread_path_the_commit_lacks_is_ignored():
    swept({}, unread=(Unread(PKG + "gone/Later.kt", "added in a later release"),))


def test_a_spec_with_markers_needs_built_sets():
    with pytest.raises(ValueError, match="markers without built source sets"):
        spec((), markers=("sharedpreferences",))


def test_a_constant_whose_value_is_on_the_next_line_resolves():
    files = {
        REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    companion object {\n        private const val KEY_LATCH =\n            "video_renderer_debug_latch_trace_enabled"\n    }\n\n    fun latch() = preferences.getBoolean(KEY_LATCH, false)\n}\n',
    }
    keys, _where = code_keys(files, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("video_renderer_debug_latch_trace_enabled",), "bool", "false")]
```

(`PKG`, `REPO`, `PREFS`, `tree`, `spec`, `code_keys`, `CodeFile`, `Key`, `ScanError`, `android` are already in the
file.)

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_android.py`
Expected: the new tests fail (`Unread` doesn't exist, so collection fails until it does; then each on its own
shape); the existing 22 pass.

- [ ] **Step 3: Extend `android.py`**

Add after `CodeFile`:

```python
@dataclass(frozen=True)
class Unread:
    """A file the sweep finds that the scanner doesn't parse, and why that is right: one path, never a pattern,
    so a file a release adds is a scanner problem and never slides under a glob."""

    path: str
    why: str
```

Add to `Spec`, after `row_classes`:

```python
    built: tuple[str, ...] = ()  # source-set names the flavor and build type include (main, gitHub, gitHubProd, release, …)
    unbuilt: tuple[str, ...] = ()  # the rest, named (debug, nightly, playStore, test, androidTest, …); a set in neither list is a scanner problem
    markers: tuple[str, ...] = ()  # lower-case texts that mark a file as touching the storage mechanism; empty: no sweep
    unread: tuple[Unread, ...] = ()  # marked files the scanner doesn't parse, each with its reason
    beyond: tuple[str, ...] = ()  # storage the scanner knows exists and leaves alone, as prose

    def __post_init__(self) -> None:
        if self.markers and not self.built:
            raise ValueError("a Spec with markers without built source sets can't sweep")
```

Add the constants `SETTINGS = "settings.gradle.kts"` and `_INCLUDE = re.compile(r'include\(\s*"?:([\w-]+)"?\s*\)')`
beside the other path constants, and `_SOURCE = (".kt", ".java")`. Replace `_STRING_CONST` with
`re.compile(r'\bconst val (\w+) =\s*"([^"]*)"')` (the `\s*` crosses a line break).

Add the sweep after `code_keys`'s helpers:

```python
def sweep(tree: Tree, spec: Spec, parsed: set[str]) -> None:
    """Every Kotlin and Java file in a built source set of every module the build includes, whose text holds a
    marker, is parsed or listed as unread; anything else is a scanner problem naming the file. A source set the
    Spec names neither way is one too. An unread path the commit lacks is ignored, so a Spec written for a newer
    release still scans the reviewed one."""
    modules = _INCLUDE.findall(tree.read(SETTINGS))
    if not modules:
        raise ScanError(f"{SETTINGS}: no include(\":module\") line")
    paths = tree.paths()
    listed = {entry.path for entry in spec.unread}
    for module in modules:
        root = f"{module}/src/"
        sets = sorted({path[len(root) :].split("/", 1)[0] for path in paths if path.startswith(root) and "/" in path[len(root) :]})
        for name in sets:
            if name in spec.unbuilt:
                continue
            if name not in spec.built:
                raise ScanError(f"{root}{name} is a source set this scanner names neither as built nor as unbuilt")
            for path in paths:
                if path.startswith(f"{root}{name}/") and path.endswith(_SOURCE) and path not in parsed and path not in listed:
                    text = tree.read(path).lower()
                    if any(marker in text for marker in spec.markers):
                        raise ScanError(f"{path} touches SharedPreferences, and the scanner neither parses it nor lists it as unread")
```

In `scan`, before `input_, where["input"] = …`:

```python
    if spec.markers:
        parsed = {code.path for code in spec.code_files} | set(editors) | {module for module, _role in spec.named_files} | {APP_MODULE}
        sweep(tree, spec, parsed)
```

(`Tree` is imported from `reap.scan.tree` in Task 1. The message names SharedPreferences because it is the one
marker today; when a second marker arrives the message names the marker that matched.)

- [ ] **Step 4: Run the reader tests, and melonDS's and WatermelonDS's**

Run: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py`
Expected: 31 + 48 + 18 passed (their `Spec`s have no markers yet, so no sweep runs).

- [ ] **Step 5: `BEYOND` on every scanner, and the registry test**

Create `tests/test_scan_apps.py`:

```python
from reap.scan.apps import SCANNERS


def test_every_scanner_states_what_it_doesnt_read():
    for name, module in SCANNERS.items():
        beyond = getattr(module, "BEYOND", None)
        assert isinstance(beyond, tuple) and beyond and all(isinstance(line, str) and line for line in beyond), name
```

Run it: it fails (no scanner has `BEYOND`). Then add, as a module constant after `SOURCE` in each:

- `retroarch.py`: `BEYOND = ("the keys inside core option files: each core's, from the cores' stored scans", "files RetroArch writes under its data folder that hold no retroarch.cfg key: playlists, input autoconfig profiles, shader presets, cheats")`
- `esde.py`: `BEYOND = ("es_input.xml, the controller bindings the first-run configurator writes", "collections and theme files under the data folder")`
- `ppsspp.py`: `BEYOND = ("the per-game config and controls files' contents: they take ppsspp.ini's and controls.ini's keys", "PSP/SYSTEM/lang.ini and the shader .ini files under PSP/SYSTEM")`
- `melonds.py` and `watermelonds.py`: `BEYOND = SPEC.beyond` placed after `SPEC`, with `beyond=` filled in
  Task 3; for this task give each `Spec` a one-line `beyond` so the test passes (melonDS:
  `("controller_config.json, the binds", "rom_data.json, the per-ROM settings")`; WatermelonDS:
  `("controller_config.json, the binds", "the per-ROM .opts files", "shader_compile_times.xml, free-keyed", "melonDualDS.opts, the settings mirror")`).

Each `BEYOND` line must be true of what the module's own docstring says it reads; the implementer checks every
line against the docstring and the app's stored scan's places, drops a line it can't confirm from those, and says
so in the report. Add to `apps/__init__.py`'s docstring: "and `BEYOND`, the storage it knows it leaves alone".

Run: `uv run pytest -q tests/test_scan_apps.py` → 1 passed.

- [ ] **Step 6: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-2-sweep.md`. Run `uv run pytest -q` and
`uv run --isolated --python 3.11 pytest -q`: Task 1's count + 10 passed, 1 skipped (9 reader tests, 1 registry).

```bash
git add src/reap/scan/apps/android.py src/reap/scan/apps/retroarch.py src/reap/scan/apps/esde.py src/reap/scan/apps/ppsspp.py src/reap/scan/apps/melonds.py src/reap/scan/apps/watermelonds.py src/reap/scan/apps/__init__.py tests/test_scan_android.py tests/test_scan_apps.py tasks/2026-10-16-scanner-sweep-task-2-sweep.md
git commit -m "feat: the Android readers sweep every built source file for SharedPreferences and fail on one the Spec neither parses nor lists; every scanner states what it leaves alone"
```

---

### Task 3: The two `Spec`s sweep; the release receiver is a code file

**Files:**
- Modify: `src/reap/scan/apps/watermelonds.py` (`RECEIVER`, the `Spec`'s five new fields), `melonds.py` (the same
  fields; `SettingsBackupManager.kt` by Step 1's branch)
- Modify: `tests/melonds_tree.py` (`settings.gradle.kts`; stub files for melonDS's unread entries),
  `tests/test_scan_melonds.py`, `tests/test_scan_watermelonds.py` (the fork's stubs and the receiver fixture)
- Create: `tasks/2026-10-16-scanner-sweep-task-3-specs.md`

**Interfaces:**
- Consumes Task 2's `Unread`, `Spec` fields, `sweep`.
- Produces: `watermelonds.RECEIVER = "app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt"`;
  WatermelonDS's scan gains `video_vulkan_fastpath_enabled` (bool, default `false`) in the default file: 129 keys.
  melonDS's scan is unchanged, or gains `SettingsBackupManager.kt`'s keys by Step 1's branch.

- [ ] **Step 1: The pre-flight's finding decides melonDS's `SettingsBackupManager.kt`**

The pre-flight reads melonDS's `app/src/main/java/me/magnum/melonds/impl/SettingsBackupManager.kt` at `2.0.1`
and reports whether any getter or setter in it names a key by a literal or a constant outside a loop over data.

- **If none:** melonDS's `Spec` lists it as
  `Unread(BACKUP_MANAGER, "the in-app backup, switched off at 2.0.1; its writes take their keys from the backup file")`
  with `BACKUP_MANAGER = PKG + "impl/SettingsBackupManager.kt"` added to `melonds.py`.
- **If some:** melonDS's `Spec` gains `CodeFile(BACKUP_MANAGER, skip=(…the data-driven functions the pre-flight
  names…))`, melonDS's made-up tree gains a `SettingsBackupManager.kt` fixture in that shape, and the stored scan
  grows by the keys the pre-flight measured (Task 4 re-accepts melonDS). The controller carries the names and the
  count into this task's dispatch.

- [ ] **Step 2: Write the failing WatermelonDS tests**

In `tests/test_scan_watermelonds.py`, add the receiver fixture and the sweep stubs to `FILES`, and the tests:

```python
RECEIVER_KT = """\
package me.magnum.melonds.debug

class ReleaseStateCommandReceiver : BroadcastReceiver() {
    private suspend fun handleIntent(context: Context, intent: Intent) {
        val entryPoint = DebugCommandEntryPoint.resolve(context)
        val toolsEnabled = entryPoint.sharedPreferences().getBoolean(KEY_RENDERER_DEBUG_TOOLS_ENABLED, false)
    }

    private fun handleSetRenderer(
        entryPoint: DebugCommandEntryPoint,
        intent: Intent,
    ) {
        val preferences = entryPoint.sharedPreferences()
        val legacyFastPathPreference =
            preferences.getBoolean(KEY_VULKAN_FASTPATH_ENABLED, false)
        preferences.edit(commit = true) {
            putString(KEY_VIDEO_RENDERER, renderer.name.lowercase(Locale.US))
        }
    }

    private fun handleSetFrameskip(entryPoint: DebugCommandEntryPoint, intent: Intent) {
        val manualValue = intent.getIntExtra(EXTRA_MANUAL_VALUE, -1)
        entryPoint.sharedPreferences().edit(commit = true) {
            putString(KEY_FRAMESKIP_MODE, mode)
            putBoolean(KEY_RENDERER_DEBUG_LATCH_TRACE_ENABLED, it)
        }
    }

    companion object {
        private const val KEY_RENDERER_DEBUG_TOOLS_ENABLED = "video_renderer_debug_tools_enabled"
        private const val KEY_VIDEO_RENDERER = "video_renderer"
        private const val KEY_VULKAN_FASTPATH_ENABLED = "video_vulkan_fastpath_enabled"
        private const val KEY_FRAMESKIP_MODE = "frameskip_mode"
        private const val EXTRA_MANUAL_VALUE = "manual_value"
        private const val KEY_RENDERER_DEBUG_LATCH_TRACE_ENABLED =
            "video_renderer_debug_latch_trace_enabled"
    }
}
"""
MARKED = "package me.magnum.melonds\n\nclass Stub(private val preferences: SharedPreferences)\n"
SETTINGS_KTS = 'rootProject.name = "WatermelonDS"\ninclude(":app")\ninclude(":common")\ninclude(":masterswitch")\ninclude(":rcheevos-api")\n'
```

`FILES` gains `watermelonds.RECEIVER: RECEIVER_KT`, `android.SETTINGS: SETTINGS_KTS`, and one `MARKED` stub at each
path in `watermelonds.SPEC.unread` (a comprehension over `watermelonds.SPEC.unread`). The receiver's `video_renderer`
write lands on the screen key the tree already declares; its other three keys are declared on no made-up screen,
so they join as code-only keys: `CODE_KEYS` gains `video_vulkan_fastpath_enabled`,
`video_renderer_debug_tools_enabled`, `frameskip_mode` and `video_renderer_debug_latch_trace_enabled`, and
`test_screen_and_code_keys_land_in_their_files`'s total becomes 59.

```python
def test_the_release_receiver_is_read():
    scan = watermelonds.scan(tree())
    assert key(scan, "video_vulkan_fastpath_enabled") == Key(PREFS, ("video_vulkan_fastpath_enabled",), "bool", "false")
    assert scan.where[key_item(PREFS, ("video_vulkan_fastpath_enabled",))].startswith(f"{watermelonds.RECEIVER}:")
    assert key(scan, "video_renderer_debug_latch_trace_enabled").type == "bool"  # the two-line constant resolves


def test_the_sweep_is_quiet_on_the_made_up_tree_and_every_unread_file_is_marked():
    watermelonds.scan(tree())
    for entry in watermelonds.SPEC.unread:
        assert "sharedpreferences" in FILES[entry.path].lower(), entry.path


def test_a_new_class_touching_preferences_is_a_scanner_problem():
    files = dict(FILES)
    files[melonds.PKG + "impl/NewStore.kt"] = MARKED
    with pytest.raises(ScanError, match=r"impl/NewStore\.kt touches SharedPreferences"):
        watermelonds.scan(tree(files))
    files = dict(FILES)
    files["app/src/debug/java/me/magnum/melonds/debug/Tool.kt"] = MARKED
    watermelonds.scan(tree(files))


def test_a_new_source_set_is_a_scanner_problem():
    files = dict(FILES)
    files["app/src/playStoreNightly/java/me/magnum/melonds/N.kt"] = "class N\n"
    with pytest.raises(ScanError, match="app/src/playStoreNightly is a source set this scanner names neither"):
        watermelonds.scan(tree(files))
```

(`melonds.PKG` is `android.PKG` re-exported; if `melonds` doesn't export it, use `android.PKG`.)

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_watermelonds.py`
Expected: the four new tests fail (`watermelonds.RECEIVER` missing; no sweep yet).

- [ ] **Step 4: WatermelonDS's `Spec`**

In `watermelonds.py`: `RECEIVER = "app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt"`;
`CodeFile(RECEIVER)` appended to `code_files` with the comment "the release receiver: its 12 writes and 2 reads
name keys by its own constants"; and:

```python
    built=("main", "gitHub", "prod", "gitHubProd", "release"),
    unbuilt=("androidTest", "debug", "gitHubNightly", "nightly", "playStore", "playStoreProd", "test"),
    markers=("sharedpreferences",),
    unread=(
        Unread(PKG + "debug/DebugCommandEntryPoint.kt", "hands the default file to the release receiver"),
        Unread(PKG + "di/MelonModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/MigrationModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/RAModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "impl/ShaderCompileTimeStore.kt", "a free-keyed file, not a place"),
        Unread(PKG + "migrations/Migration34to35.kt", "legacy renames at upgrade"),
        Unread(PKG + "migrations/Migration40to41.kt", "legacy renames at upgrade"),
        Unread(PKG + "migrations/Migration6to7.kt", "legacy renames at upgrade"),
        Unread(PKG + "ui/settings/PreferenceFragmentHelper.kt", "persists picker grants; writes no key"),
        Unread(PKG + "ui/settings/fragments/GeneralPreferencesFragment.kt", "a screen fragment; its own writes name keys the repository reads"),
        Unread(PKG + "ui/settings/fragments/InputPreferencesFragment.kt", "a screen fragment; its own writes name keys the repository reads"),
        Unread(PKG + "ui/settings/fragments/SoftInputBehaviourPreferencesFragment.kt", "a screen fragment; its own writes name keys the repository reads"),
        Unread(PKG + "ui/settings/fragments/VideoPreferencesFragment.kt", "a screen fragment; its own writes name keys the repository reads"),
        Unread(JAVA + "me/magnum/melondualds/RetroAchievementsHostOverrideReceiver.kt", "delegates to the endpoint storage, which is read"),
    ),
    beyond=(
        "controller_config.json, the binds",
        "rom_data.json and the per-ROM .opts files",
        "shader_compile_times.xml, free-keyed",
        "melonDualDS.opts, the settings mirror, written from the default file while save_internal_config_as_file is on",
    ),
```

(`JAVA` and `PKG` come from `android`; import `Unread` and `JAVA`.) The module docstring's sentence on the
receiver changes from "are not places: recorded in the task file" to say the receiver is a code file and the
rest are `beyond`.

- [ ] **Step 5: melonDS's `Spec` and tree**

In `melonds.py`:

```python
    built=("main", "gitHub", "prod", "gitHubProd", "release"),
    unbuilt=("androidTest", "debug", "gitHubNightly", "nightly", "playStore", "playStoreProd", "test"),
    markers=("sharedpreferences",),
    unread=(
        Unread(PKG + "di/MelonModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/MigrationModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/RAModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "migrations/Migration34to35.kt", "legacy renames at upgrade"),
        Unread(PKG + "migrations/Migration6to7.kt", "legacy renames at upgrade"),
        Unread(PKG + "ui/settings/PreferenceFragmentHelper.kt", "persists picker grants; writes no key"),
        Unread(PKG + "ui/settings/fragments/GeneralPreferencesFragment.kt", "a screen fragment; its own writes name keys the repository reads"),
        Unread(PKG + "ui/settings/fragments/InputPreferencesFragment.kt", "a screen fragment; its own writes name keys the repository reads"),
        Unread(PKG + "ui/settings/fragments/SoftInputBehaviourPreferencesFragment.kt", "a screen fragment; its own writes name keys the repository reads"),
        # plus SettingsBackupManager.kt as Step 1 decided
    ),
    beyond=("controller_config.json, the binds", "rom_data.json, the per-ROM settings"),
```

`tests/melonds_tree.py`'s `FILES` gains `android.SETTINGS` with melonDS's four includes and a `MARKED` stub (the
same text as WatermelonDS's) at each `melonds.SPEC.unread` path that `FILES` doesn't already hold (the fragments
`GeneralPreferencesFragment.kt` etc. are already there as `fragment(...)` texts: they hold no marker, and that is
fine — an unread entry on an unmarked file is simply unused). Add to `tests/test_scan_melonds.py`:

```python
def test_the_sweep_is_quiet_and_a_new_class_touching_preferences_is_a_scanner_problem():
    melonds.scan(tree())
    files = dict(FILES)
    files[melonds.PKG + "impl/NewStore.kt"] = "class NewStore(private val preferences: SharedPreferences)\n"
    with pytest.raises(ScanError, match=r"impl/NewStore\.kt touches SharedPreferences"):
        melonds.scan(tree(files))
```

(WatermelonDS's `FILES` is built over `base.FILES`, so it inherits the settings file and melonDS's stubs; its own
comprehension adds the fork's.)

- [ ] **Step 6: Run the tests**

Run: `uv run pytest -q tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_android.py tests/test_scan_apps.py`
Expected: 49 + 22 + 31 + 1 passed.

- [ ] **Step 7: Offline runs on both clones**

Write `offline.py` in your scratch folder: for each app, build a `DictTree`-like tree over the clone (a `Tree`
subclass whose `read` opens the file and whose `paths` walks the clone with `os.walk`, skipping `.git`), run the
scanner, and print the key count and places; for melonDS also dump the stored-scan text with
`dump_stored(StoredScan("melonds", Source(melonds.SOURCE, "2.0.1", "5ec3648d68382dea9c17d6fbf02544e5c2c0afed"), scan.facts))`
and compare with `src/reap/data/apps/melonds.scan.json`.

Expected: WatermelonDS `129 keys in 9 places` with no ScanError (the sweep is quiet: every marked file in the
built sets of the four modules is parsed or listed); melonDS `60 keys in 7 places; byte-identical` (or Step 1's
measured count, not identical, if the branch added the backup manager). A ScanError naming a file is a finding:
report the file, don't add it blindly — the pre-flight listed the expected 28 and 17 marked files, and a file
outside those lists is new information.

- [ ] **Step 8: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-3-specs.md` with Step 7's lines and Step 1's branch. Run
`uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`: Task 2's count + 5 passed, 1 skipped.

```bash
git add src/reap/scan/apps/watermelonds.py src/reap/scan/apps/melonds.py tests/melonds_tree.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py tasks/2026-10-16-scanner-sweep-task-3-specs.md
git commit -m "feat: melonDS's and WatermelonDS's scanners sweep their built source sets; the release receiver is a code file"
```

---

### Task 4: Re-accept, and the docs say the sweep is built

**Files:**
- Modify (generated by `accept`): `src/reap/data/apps/watermelonds.scan.json`, `watermelonds.yaml`; melonDS's pair
  only if Task 3 changed its scan
- Modify: `docs/spec.md` (the Status paragraph), `docs/topics/scanning.md` ("Keeping up with releases": the sweep is
  built; "Starting facts" WatermelonDS row's key count)
- Create: `tasks/2026-10-16-scanner-sweep-task-4-accept.md`

- [ ] **Step 1: Scan and accept WatermelonDS (network)**

Run: `uv run python -m reap.scan apps scan watermelonds`
Expected: `watermelonds 0.8.0.rc2 (6f716d7) against the stored scan (0.8.0.rc2)` with `New (1):` naming
`me.magnum.melondualds_preferences.xml` `video_vulkan_fastpath_enabled` at `…ReleaseStateCommandReceiver.kt:108`,
and nothing Gone or Changed. Then `uv run python -m reap.scan apps accept watermelonds`: `accepted 0.8.0.rc2
(6f716d7): 129 keys in 9 places`. Then `… scan watermelonds --reviewed`: reproduces; `… scan watermelonds`: No
change. If the pack's pick has moved to a newer release, record what you got in the task file and follow the
WatermelonDS plan's Task 4 Step 1 rule (one round of fixing, then stop and report).

- [ ] **Step 2: melonDS and the other three**

Run `uv run python -m reap.scan apps scan melonds --reviewed`: reproduces (or, by Task 3 Step 1's branch, `scan
melonds` shows the new keys and `accept melonds` stores them, then `--reviewed` reproduces). Run `--reviewed` for
`retroarch`, `esde` and `ppsspp`: each reproduces.

- [ ] **Step 3: Docs**

`docs/spec.md`, Status paragraph: "and the nightly run and the sweep in [Maintenance](#maintenance), are not built
yet" becomes "and the nightly run in [Maintenance](#maintenance), are not built yet" (the sweep is).

`docs/topics/scanning.md`, "Keeping up with releases": the sentence "The run and the sweep below are specified
and not yet built." becomes "The run is specified and not yet built; the sweep is built, in the Android readers."
The "Starting facts" WatermelonDS row: "its own scanner … Scanned 2026-10-16" stays; nothing in it counts keys.
`docs/architecture.md`'s `scan/apps/` row gains ", and sweeps every built source file for a file that touches
SharedPreferences and isn't parsed or listed" after "the build)".

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`.

- [ ] **Step 4: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-4-accept.md` with every command's output line. Run `uv run pytest -q`
and `uv run --isolated --python 3.11 pytest -q`: Task 3's count, 1 skipped.

```bash
git add src/reap/data/apps/watermelonds.scan.json src/reap/data/apps/watermelonds.yaml docs/spec.md docs/topics/scanning.md docs/architecture.md tasks/2026-10-16-scanner-sweep-task-4-accept.md
git commit -m "feat: WatermelonDS's stored scan gains the release receiver's key; the sweep is built"
```

(add melonDS's two data files to the same `git add` if Step 2 accepted it.)

## After the run

- Copy the uncommitted `tasks/` and `plans/` files to the main checkout; ask the user before removing the
  worktree. Merging needs the user's word.
- Next: plan 3, the nightly run (the workflow, one issue per app and release, the triage prompt), which needs the
  user's decisions on the repository, the token and the issue format.
- Parked, unchanged: the DI-wiring pin (now visible as three `unread` entries per app); parsing screen fragments; a
  DataStore marker; the deferred reader minors in `tasks/2026-10-16-watermelonds-scanner-run.md`.
