# Scanner Sweep Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task and per review, on branch `scanner-sweep` created from `main` (at or after `eb781b9`) in a worktree
> (superpowers:using-git-worktrees), with a read-only pre-flight subagent applying Tasks 1–3 in a scratch copy
> before Task 1, as the last three scanner plans were run (`tasks/2026-10-16-watermelonds-scanner-run.md` has the
> worktree mechanics: the SDD workspace and briefs made by hand, one plain command per call, review packages as
> three `git log/diff` redirects, task files added by name). Steps use checkbox (`- [ ]`) syntax for tracking.
> The run's record is `tasks/2026-10-16-scanner-sweep-run.md`.
>
> - **Task 4 needs the network** (it re-accepts WatermelonDS). Tasks 1–3 run on made-up trees and local git
>   repositories only.
> - **The pre-flight's offline runs** use the two clones the research left, both read-only: melonDS `2.0.1` at
>   `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/f8ade4b3-5759-4f57-8289-30cce31a0062/scratchpad/melonds/src/melonDS-android/`
>   and WatermelonDS `0.8.0.rc2` at
>   `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/c8f1a7df-622a-499d-aa26-24af8723b12d/scratchpad/watermelonds/src/WatermelonDS/`
>   (if either is gone, clone shallow at the tag: `https://github.com/rafaelvcaetano/melonDS-android.git` at
>   `2.0.1`, `https://github.com/SapphireRhodonite/WatermelonDS.git` at `0.8.0.rc2`). The pre-flight's first
>   measurement is melonDS's `app/src/main/java/me/magnum/melonds/impl/SettingsBackupManager.kt` at `2.0.1`:
>   whether it names any key by a literal or a constant outside a loop over data (Task 3 Step 1 has the
>   answer).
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

**Tech Stack:** Python ≥3.11, the `git` executable (maintainers only; 2.45 or later: the cache's
`git --no-lazy-fetch` needs 2.45, and `git fetch --refetch` 2.36), pytest.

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
  module inside the `reap.scan` unit (layer 3) and imports `reap.errors` only.
- **Stored scans don't change by accident:** RetroArch's, ES-DE's and PPSSPP's reproduce byte for byte after
  every task (`uv run python -m reap.scan apps scan <app> --reviewed` is network; the offline check is their
  test suites plus Task 1's unchanged `scan` bodies). melonDS's reproduces byte for byte. WatermelonDS's changes
  by exactly the receiver's keys (Task 3) and is re-accepted in Task 4.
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
    `paths(prefix: str = "") -> list[str]` (sorted, every file path that starts with `prefix` at the commit), `reads: set[str]`
    (every path `read` was called with), and `__call__(path) -> str` delegating to `read`, so the readers that
    take a `read` function accept a `Tree`;
  - `class DictTree(Tree)`: `DictTree(files: Mapping[str, str])`;
  - `class GitTree(Tree)`: `GitTree(cache, url: str, ref: str, commit: str)`; `read` caches each file's text;
    `paths` calls `cache.fetch_files(url, ref, commit)` once, then `cache.paths(url, commit, prefix)`.
- Produces, in `GitCache`: `paths(url, commit, prefix="") -> list[str]`; `fetch_files(url, ref, commit) -> None`.
- Changes every scanner's `scan` to `scan(tree: Tree) -> Scan`; `android.scan(spec, tree)`.
- Consumed by Task 2 (the sweep calls `tree.paths` and `tree.read`) and Task 3.

- [x] **Step 1: Write the failing tests for `Tree`**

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

- [x] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_tree.py`
Expected: an ImportError at collection (`reap.scan.tree` doesn't exist).

- [x] **Step 3: Write `src/reap/scan/tree.py`**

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

- [x] **Step 4: Run the tree tests**

Run: `uv run pytest -q tests/test_scan_tree.py`
Expected: 3 passed.

- [x] **Step 5: Write the failing git-cache tests**

Append to `tests/test_scan_git.py` (the `upstream` fixture and `_git` helper are there; `import re` joins its
imports):

```python
def test_paths_lists_the_files_under_a_prefix_at_a_commit(tmp_path, upstream):
    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache")
    commit = _git(upstream, "rev-parse", "v1.10.0")
    cache.fetch(url, "refs/tags/v1.10.0", commit)
    assert cache.paths(url, commit) == ["a.txt", "dir/b.txt"]
    assert cache.paths(url, commit, "dir/") == ["dir/b.txt"]
    assert cache.paths(url, commit, "nothing/") == []
    assert cache.paths(url, commit, "di") == ["dir/b.txt"]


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


def test_fetch_files_that_bring_nothing_is_a_scan_error(tmp_path, upstream):
    def run(args, **kwargs):
        if args[1:3] == ["fetch", "--quiet"] and "--refetch" in args:
            return subprocess.CompletedProcess(args, 0, "", "")
        return subprocess.run(args, **kwargs)

    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache", run=run)
    commit = _git(upstream, "rev-parse", "v1.10.0")
    cache.fetch(url, "refs/tags/v1.10.0", commit)
    with pytest.raises(ScanError, match=re.escape(f"{url}: the files of {commit[:7]} didn't arrive")):
        cache.fetch_files(url, "refs/tags/v1.10.0", commit)
```

and add to `test_reading_a_source_that_was_never_fetched_is_a_scan_error`:

```python
    with pytest.raises(ScanError, match="hasn't been fetched"):
        GitCache(tmp_path / "cache").fetch_files(upstream.as_uri(), "refs/tags/v1.10.0", _git(upstream, "rev-parse", "v1.10.0"))
```

- [x] **Step 6: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_git.py`
Expected: the three new tests and the never-fetched test fail with
`AttributeError: 'GitCache' object has no attribute 'paths'` / `fetch_files`.

- [x] **Step 7: Add `paths` and `fetch_files` to `GitCache`**

In `src/reap/scan/gitcache.py`, after `read`:

```python
    def paths(self, url: str, commit: str, prefix: str = "") -> list[str]:
        """Every file path that starts with `prefix` at `commit`, sorted. The trees are in the cache without the
        files. `prefix` is text, not a git pathspec, as in every Tree: `dir` takes in `dir2/` too, and a folder
        is named with its `/`."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            raise ScanError(f"{url} hasn't been fetched, so there's nothing to list")
        listed = self._git("ls-tree", "-r", "-z", "--name-only", commit, cwd=repo)
        return sorted(name for name in listed.split("\0") if name and name.startswith(prefix))

    def fetch_files(self, url: str, ref: str, commit: str) -> None:
        """The files of `commit`, fetched in one go for a scanner that reads hundreds of them. Nothing is
        fetched when no file is missing. Git 2.36 or later (`--refetch`). `--no-filter` because the first,
        blob-less fetch stored `blob:none` as the remote's filter, and `--refetch` would inherit it and fetch
        no files. A file still missing afterwards (a fetch that brought none, or `ref` moved to another commit)
        is a ScanError, not a silent fall back to one download per read."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            raise ScanError(f"{url} hasn't been fetched, so there's nothing to list")
        if not self._missing(repo, commit):
            return
        self._git("fetch", "--quiet", "--refetch", "--no-filter", "--depth", "1", "--no-tags", url, f"+{ref}:{ref}", cwd=repo)
        if self._missing(repo, commit):
            raise ScanError(f"{url}: the files of {commit[:7]} didn't arrive")

    def _missing(self, repo: Path, commit: str) -> bool:
        """Whether any object of `commit` is missing from the cache, as a blob-less fetch leaves its files."""
        listed = self._git("rev-list", "--objects", "--missing=print", commit, cwd=repo)
        return any(line.startswith("?") for line in listed.splitlines())
```

(`ls-tree -r --name-only` lists blobs only. `paths` lists the whole tree and filters by `startswith`, so a prefix
is text, as in `DictTree`: `di` takes in `dir/`, where a git pathspec would match whole path components only.
`fetch_files` refuses a source that was never fetched; passes `--no-filter`, because the first, blob-less fetch
stored `blob:none` as the remote's filter and `--refetch` would inherit it and fetch no files; and checks again
after the fetch, so files that didn't arrive are a ScanError, not a silent fall back to one download per read.)
Update the module docstring's last sentence: a scanner that sweeps fetches the commit's files in one go instead.

- [x] **Step 8: Run the git tests**

Run: `uv run pytest -q tests/test_scan_git.py`
Expected: all pass (the fixture's `upstream` repository allows filters, so `--refetch` works against it).

- [x] **Step 9: Every scanner reads from a `Tree`**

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

- [x] **Step 10: Run the scanner and CLI tests**

Run: `uv run pytest -q tests/test_scan_retroarch.py tests/test_scan_esde.py tests/test_scan_ppsspp.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_android.py tests/test_scan_cli.py tests/test_architecture.py`
Expected: all pass, the same counts as before this task (no scanner behaviour changed).

- [x] **Step 11: Docs**

`docs/architecture.md`, Modules table, after the `scan/gitcache.py, scan/release.py` row:

``| `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, the paths read), `DictTree` for tests, `GitTree` over the cache, which fetches a commit's files in one go on the first `paths` | [scanning.md](topics/scanning.md#the-app-scan) |``

`docs/topics/scanning.md`, "The app scan" step 2, the bullet "Only the files a scanner reads are downloaded, each
when it's first read." becomes "Only the files a scanner reads are downloaded, each when it's first read; a
scanner that sweeps the tree ([Keeping up with releases](#keeping-up-with-releases)) fetches the commit's files
in one go instead (a few megabytes)." The bullet after it, "Nothing is checked out, and a commit already in the
cache isn't fetched again.", gains ", except that a scanner that sweeps fetches its files once. If that fetch leaves
a file missing, the scan stops with an error rather than download each file on its own."

`docs/architecture.md`, Testing seams, the "app source" row: in code "each scanner's `scan(tree)`", in tests "a
`DictTree` over a made-up source tree" (the rest of the row unchanged). `src/reap/scan/cli.py` drops `Callable`
from its typing import, unused once `_reader` is gone.

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [x] **Step 12: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-1-tree.md` (the repo's task-file shape; stamps from
`date "+%Y-%m-%d %H:%M %Z"`). Run `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`: 716
passed, 1 skipped (B + 6).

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
    `Spec` without them and Task 3 fills them; a `Spec` with `markers` and no `built`, a marker not in lower
    case, and a set both built and unbuilt are each a ValueError);
  - `SETTINGS = "settings.gradle.kts"`, `_INCLUDE = re.compile(r'\binclude\(\s*"?:([\w-]+)"?\s*\)')`,
    `_INCLUDE_CALL = re.compile(r"\binclude\s*\(")`;
  - `sweep(tree, spec, parsed: set[str], opened: set[str]) -> None`: raises ScanError on a marked file the `Spec`
    neither parses nor lists, on a getter or setter in a marked file of `opened` (listed or not), on a set it
    names neither way, on an `include` call it can't read, on no `include`, on an included module with no source
    set, and on a missing `settings.gradle.kts`; returns nothing otherwise;
  - `scan` calls `sweep` when `spec.markers` is non-empty, with `parsed` = the code files' paths and the
    editors, and `opened` = the named-file modules and `APP_MODULE` less `parsed` (read for their opener only);
  - `_STRING_CONST` matches a value on the line after `=`.
- Produces, on every scanner module: `BEYOND: tuple[str, ...]`, non-empty.
- Consumed by Task 3 (the two `Spec`s) and the registry test.

- [x] **Step 1: Write the failing reader tests**

Append to `tests/test_scan_android.py` (its `tree(files)` returns a `DictTree` after Task 1; `spec(...)` builds a
`Spec`; extend `spec()` to pass through `built=()`, `unbuilt=()`, `markers=()`, `unread=()`, `beyond=()`):

```python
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


def swept(files, unread=(), opened=(), settings=SETTINGS_KTS, **sets):
    code = (CodeFile(REPO),)
    files = {android.SETTINGS: settings, REPO: REPO_KT, COMMON: "object Util\n", **files}
    android.sweep(tree(files), spec(code, unread=unread, **{**SETS, **sets}), {REPO}, set(opened))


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
    legacy = PKG + "other/Legacy.java"
    with pytest.raises(ScanError, match=r"other/Legacy\.java touches SharedPreferences"):
        swept({legacy: "package me.magnum.melonds.other;\n\nclass Legacy {\n    private SharedPreferences preferences;\n}\n"})


def test_an_unbuilt_set_is_not_swept():
    swept({DEBUG: OTHER_KT})


def test_a_source_set_the_spec_doesnt_name_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"app/src/nightly is a source set this scanner names neither as built nor as unbuilt"):
        swept({"app/src/nightly/java/me/magnum/melonds/N.kt": PLAIN_KT})


def test_every_included_module_is_swept():
    with pytest.raises(ScanError, match=r"common/src/main/java/me/magnum/common/Util\.kt touches SharedPreferences"):
        swept({COMMON: OTHER_KT})
    with pytest.raises(ScanError, match=r"settings\.gradle\.kts isn't in the source"):
        android.sweep(tree({REPO: REPO_KT}), spec((CodeFile(REPO),), **SETS), {REPO}, set())


def test_an_include_the_scanner_cant_read_is_a_scanner_problem():
    unreadable = r"settings\.gradle\.kts: an include the scanner can't read \(one module per include\(\":module\"\) call\)"
    with pytest.raises(ScanError, match=unreadable):
        swept({}, settings='include(":app", ":common")\n')
    with pytest.raises(ScanError, match=unreadable):
        swept({}, settings='include(":app")\ninclude(":common")\ninclude(":libs:extra")\n')
    with pytest.raises(ScanError, match=unreadable):  # a word ending in include is no call, so it can't stand in for one
        swept({"x/src/main/java/me/magnum/x/X.kt": OTHER_KT}, settings='include(":common", ":x")\nmyinclude(":app")\n')
    with pytest.raises(ScanError, match=r'settings\.gradle\.kts: no include\(":module"\) line'):
        swept({}, settings='rootProject.name = "Example"\n')


def test_an_included_module_with_no_source_set_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"extra/src/ has no source set at this commit"):
        swept({}, settings=SETTINGS_KTS + 'include(":extra")\n')
    moved = {"extra/build.gradle.kts": "plugins {}\n", "libs/extra/src/main/java/me/magnum/extra/Extra.kt": OTHER_KT}
    with pytest.raises(ScanError, match=r"extra/src/ has no source set at this commit"):
        swept(moved, settings=SETTINGS_KTS + 'include(":extra")\n')


APP_MODULE_KT = """\
package me.magnum.melonds.di

object AppModule {
    fun preferences(context: Context): SharedPreferences = PreferenceManager.getDefaultSharedPreferences(context)
}
"""


def test_a_getter_or_setter_in_a_file_read_only_for_its_opener_is_a_scanner_problem():
    swept({android.APP_MODULE: APP_MODULE_KT}, opened=(android.APP_MODULE,))
    reading = APP_MODULE_KT.replace("\n}\n", '\n\n    fun flag(context: Context) = preferences(context).getBoolean("x", false)\n}\n')
    message = r"di/AppModule\.kt holds a preferences getter or setter the scanner doesn't read"
    with pytest.raises(ScanError, match=message):
        swept({android.APP_MODULE: reading}, opened=(android.APP_MODULE,))
    with pytest.raises(ScanError, match=message):
        swept({android.APP_MODULE: reading}, opened=(android.APP_MODULE,), unread=(Unread(android.APP_MODULE, "listed by mistake"),))


def test_an_unread_path_the_commit_lacks_is_ignored():
    swept({}, unread=(Unread(PKG + "gone/Later.kt", "added in a later release"),))


def test_a_spec_with_markers_needs_built_sets():
    with pytest.raises(ValueError, match="markers without built source sets"):
        spec((), markers=("sharedpreferences",))


def test_a_marker_not_in_lower_case_or_a_set_both_built_and_unbuilt_is_a_spec_problem():
    with pytest.raises(ValueError, match="a marker must be lower case: SharedPreferences"):
        spec((), built=("main",), markers=("SharedPreferences",))
    with pytest.raises(ValueError, match="a source set is both built and unbuilt: main"):
        spec((), built=("main",), unbuilt=("debug", "main"), markers=("sharedpreferences",))


def test_a_constant_whose_value_is_on_the_next_line_resolves():
    files = {
        REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    companion object {\n        private const val KEY_LATCH =\n            "video_renderer_debug_latch_trace_enabled"\n    }\n\n    fun latch() = preferences.getBoolean(KEY_LATCH, false)\n}\n',
    }
    keys, _where = code_keys(files, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("video_renderer_debug_latch_trace_enabled",), "bool", "false")]
```

(`Unread` joins the file's `from reap.scan.apps.android import CodeFile, Spec` line; `PKG`, `REPO`, `PREFS`,
`tree`, `spec`, `code_keys`, `CodeFile`, `Key`, `ScanError`, `android` are already in the file.)

- [x] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_android.py`
Expected: the new tests fail (`Unread` doesn't exist, so collection fails until it does; then each on its own
shape); the existing 22 pass.

- [x] **Step 3: Extend `android.py`**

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
        upper = [marker for marker in self.markers if marker != marker.lower()]
        if upper:  # the sweep lower-cases the text, so such a marker would never match
            raise ValueError(f"a marker must be lower case: {', '.join(upper)}")
        both = sorted(set(self.built) & set(self.unbuilt))
        if both:  # the sweep would skip it as unbuilt
            raise ValueError(f"a source set is both built and unbuilt: {', '.join(both)}")
```

Add the constants `SETTINGS = "settings.gradle.kts"`, `_INCLUDE = re.compile(r'\binclude\(\s*"?:([\w-]+)"?\s*\)')`
(`\b`, so a word ending in `include` is no call), `_INCLUDE_CALL = re.compile(r"\binclude\s*\(")` (every include
call, which `_INCLUDE` must read) and `_SOURCE = (".kt", ".java")` beside the other path constants. Replace
`_STRING_CONST` with `re.compile(r'\bconst val (\w+) =\s*"([^"]*)"')` (the `\s*` crosses a line break).

Add the sweep after `code_keys`'s helpers:

```python
def sweep(tree: Tree, spec: Spec, parsed: set[str], opened: set[str]) -> None:
    """Every Kotlin and Java file in a built source set of every module the build includes, whose text holds a
    marker, is parsed or listed as unread; anything else is a scanner problem naming the file. A file in `opened` is
    read only for the call that opens its preferences file, so a getter or setter in it is a scanner problem, listed
    as unread or not. A source set the Spec names neither way is one too, and so are an include the sweep can't read
    (it reads one module per include(":module") call) and an included module with no source set: no module goes
    unswept. An unread path the commit lacks is ignored, so a Spec written for a newer release still scans the
    reviewed one."""
    settings = tree.read(SETTINGS)
    modules = _INCLUDE.findall(settings)
    if len(_INCLUDE_CALL.findall(settings)) != len(modules):
        raise ScanError(f"{SETTINGS}: an include the scanner can't read (one module per include(\":module\") call)")
    if not modules:
        raise ScanError(f"{SETTINGS}: no include(\":module\") line")
    paths = tree.paths()
    listed = {entry.path for entry in spec.unread}
    for module in modules:
        root = f"{module}/src/"
        sets = sorted({path[len(root) :].split("/", 1)[0] for path in paths if path.startswith(root) and "/" in path[len(root) :]})
        if not sets:
            raise ScanError(f"{module}/src/ has no source set at this commit")
        for name in sets:
            if name in spec.unbuilt:
                continue
            if name not in spec.built:
                raise ScanError(f"{root}{name} is a source set this scanner names neither as built nor as unbuilt")
            for path in paths:
                if not (path.startswith(f"{root}{name}/") and path.endswith(_SOURCE)) or path in parsed:
                    continue
                if path in listed and path not in opened:
                    continue
                text = tree.read(path)
                if not any(marker in text.lower() for marker in spec.markers):
                    continue
                if path not in opened:
                    raise ScanError(f"{path} touches SharedPreferences, and the scanner neither parses it nor lists it as unread")
                if _CALL.search(text):
                    raise ScanError(f"{path} holds a preferences getter or setter the scanner doesn't read")
```

In `scan`, before `input_, where["input"] = …`:

```python
    if spec.markers:
        parsed = {code.path for code in spec.code_files} | set(editors)
        opened = ({module for module, _role in spec.named_files} | {APP_MODULE}) - parsed  # read for their opener only
        sweep(tree, spec, parsed, opened)
```

(`Tree` is imported from `reap.scan.tree` in Task 1. The message names SharedPreferences because it is the one
marker today; when a second marker arrives the message names the marker that matched.)

- [x] **Step 4: Run the reader tests, and melonDS's and WatermelonDS's**

Run: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py`
Expected: 35 + 48 + 18 passed (their `Spec`s have no markers yet, so no sweep runs).

- [x] **Step 5: `BEYOND` on every scanner, and the registry test**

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
- `esde.py`: `BEYOND = ("es_input.xml, the per-pad bindings InputManager writes", "collections and theme files under the data folder")`;
  its docstring's InputManager.cpp bullet says es_input.xml, the per-pad bindings InputManager writes, is checked
  for its path's token only and not read
- `ppsspp.py`: `BEYOND = ("the per-game config and controls files' contents: they take ppsspp.ini's and controls.ini's keys",)`
- `melonds.py` and `watermelonds.py`: `BEYOND = SPEC.beyond` placed after `SPEC`, with `beyond=` filled in
  Task 3; for this task give each `Spec` a placeholder `beyond` so the test passes (melonDS:
  `("controller_config.json, the binds", "rom_data.json, the per-ROM settings")`; WatermelonDS:
  `("the per-ROM .opts files", "shader_compile_times.xml, free-keyed", "melonDualDS.opts, the settings mirror")`).

Each `BEYOND` line must be confirmable: every file it names is named by the module's own docstring or by a place
in the app's stored scan, every folder it puts storage under is a place, and neither says the scanner reads that
storage's keys or contradicts the line. The implementer checks every line so, drops a line it can't confirm, and
says so in the report. Add to `apps/__init__.py`'s docstring: "and `BEYOND`, the storage it knows it leaves alone".

Run: `uv run pytest -q tests/test_scan_apps.py` → 1 passed.

- [x] **Step 6: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-2-sweep.md`. Run `uv run pytest -q` and
`uv run --isolated --python 3.11 pytest -q`: 730 passed, 1 skipped (Task 1's 716, 13 reader tests, 1 registry).

```bash
git add src/reap/scan/apps/android.py src/reap/scan/apps/retroarch.py src/reap/scan/apps/esde.py src/reap/scan/apps/ppsspp.py src/reap/scan/apps/melonds.py src/reap/scan/apps/watermelonds.py src/reap/scan/apps/__init__.py tests/test_scan_android.py tests/test_scan_apps.py tasks/2026-10-16-scanner-sweep-task-2-sweep.md
git commit -m "feat: the Android readers sweep every built source file for SharedPreferences and fail on one the Spec neither parses nor lists; every scanner states what it leaves alone"
```

---

### Task 3: The two `Spec`s sweep; the release receiver is a code file

**Files:**
- Modify: `src/reap/scan/apps/watermelonds.py` (`RECEIVER`, the `Spec`'s five new fields), `melonds.py` (the same
  fields; `SettingsBackupManager.kt` as an unread entry, by Step 1)
- Modify: `tests/melonds_tree.py` (`settings.gradle.kts`; `MARKED` and `LISTENER`; the marker in its fixtures at
  unread paths and stubs for the rest; a stub in each non-app module),
  `tests/test_scan_melonds.py`, `tests/test_scan_watermelonds.py` (the fork's stubs and the receiver fixture)
- Create: `tasks/2026-10-16-scanner-sweep-task-3-specs.md`

**Interfaces:**
- Consumes Task 2's `Unread`, `Spec` fields, `sweep`.
- Produces: `watermelonds.RECEIVER = "app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt"`;
  WatermelonDS's scan gains `video_vulkan_fastpath_enabled` (bool, default `false`) in the default file: 129 keys.
  melonDS's scan is unchanged.

- [x] **Step 1: The pre-flight's finding decides melonDS's `SettingsBackupManager.kt`**

The pre-flight read melonDS's `app/src/main/java/me/magnum/melonds/impl/SettingsBackupManager.kt` at `2.0.1`: no
getter or setter in it names a key by a literal or a constant outside `restore`'s loop over the backup file's
keys. So melonDS's `Spec` lists it as
`Unread(BACKUP_MANAGER, "the in-app backup, switched off at 2.0.1; its writes take their keys from the backup file")`
with `BACKUP_MANAGER = PKG + "impl/SettingsBackupManager.kt"` added to `melonds.py`, and melonDS's scan doesn't
change.

- [x] **Step 2: Write the failing WatermelonDS tests**

In `tests/test_scan_watermelonds.py`, import `LISTENER` and `MARKED` from `tests/melonds_tree.py`, add the receiver
fixture and the settings file to `FILES`, and the tests:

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
SETTINGS_KTS = 'rootProject.name = "WatermelonDS"\ninclude(":app")\ninclude(":common")\ninclude(":masterswitch")\ninclude(":rcheevos-api")\n'
```

`FILES` gains `watermelonds.RECEIVER: RECEIVER_KT` and `android.SETTINGS: SETTINGS_KTS`; its Input and Video
fragments take `LISTENER` as their `extra`, so a fixture the tree holds at an unread path carries the marker in the
real file's shape; and after the literal, `FILES.update({entry.path: MARKED for entry in watermelonds.SPEC.unread if
entry.path not in FILES})` gives each unread path the tree lacks a stub. The receiver's `video_renderer`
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
    files[android.PKG + "impl/NewStore.kt"] = MARKED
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

(`melonds` doesn't re-export `PKG`, so the tests write `android.PKG`.)

- [x] **Step 3: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_watermelonds.py`
Expected: the four new tests fail (`watermelonds.RECEIVER` missing; no sweep yet).

- [x] **Step 4: WatermelonDS's `Spec`**

In `watermelonds.py`: `RECEIVER = "app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt"`;
`CodeFile(RECEIVER)` appended to `code_files` with the comment "the release receiver: its 13 writes on 12 keys and its
2 reads name keys by its own constants"; and:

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
        Unread(PKG + "migrations/Migration34to35.kt", "a one-time upgrade step: renames input_show_soft to soft_input_behaviour"),
        Unread(PKG + "migrations/Migration40to41.kt", "a one-time upgrade step: trims ra_username"),
        Unread(PKG + "migrations/Migration6to7.kt", "a one-time upgrade step: resets bios_dir, rom_search_dirs and sram_dir to empty sets"),
        Unread(PKG + "ui/settings/PreferenceFragmentHelper.kt", "persists picker grants and reads or writes picks through the element's key; names no key"),
        Unread(PKG + "ui/settings/fragments/GeneralPreferencesFragment.kt", "a screen fragment: it reads by keys its screens declare and writes none"),
        Unread(PKG + "ui/settings/fragments/InputPreferencesFragment.kt", "a screen fragment: it reads by keys its screens declare and writes none"),
        Unread(PKG + "ui/settings/fragments/VideoPreferencesFragment.kt", "a screen fragment: it writes video_retroarch_shader_source, a key the repository reads, and keys its screens declare"),
        Unread(JAVA + "me/magnum/melondualds/RetroAchievementsHostOverrideReceiver.kt", "delegates to the endpoint storage, which is read"),
    ),
    beyond=(
        "controller_config.json, the binds",
        "rom_data.json and the per-ROM .opts files",
        "shader_compile_times.xml, free-keyed",
        "melonDualDS.opts, the settings mirror, written from the default file while save_internal_config_as_file is on",
    ),
```

(`JAVA` and `PKG` come from `android`; import `Unread` and `JAVA`.) The module docstring says the receiver is a
code file; its not-places sentence says `beyond` records the ones that are storage; and a new sentence names the
private binds file controller_config.json and the per-ROM rom_data.json, which the fork keeps from melonDS and the
scanner leaves alone, so every `beyond` line is confirmable by Task 2's rule. No entry for
`SoftInputBehaviourPreferencesFragment.kt`: the readers parse it as an editor.

- [x] **Step 5: melonDS's `Spec` and tree**

In `melonds.py`:

```python
    built=("main", "gitHub", "prod", "gitHubProd", "release"),
    unbuilt=("androidTest", "debug", "gitHubNightly", "nightly", "playStore", "playStoreProd", "test"),
    markers=("sharedpreferences",),
    unread=(
        Unread(PKG + "di/MelonModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/MigrationModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/RAModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "migrations/Migration34to35.kt", "a one-time upgrade step: renames input_show_soft to soft_input_behaviour"),
        Unread(PKG + "migrations/Migration6to7.kt", "a one-time upgrade step: resets bios_dir, rom_search_dirs and sram_dir to empty sets"),
        Unread(PKG + "ui/settings/PreferenceFragmentHelper.kt", "persists picker grants and reads or writes picks through the element's key; names no key"),
        Unread(PKG + "ui/settings/fragments/GeneralPreferencesFragment.kt", "a screen fragment: it reads by keys its screens declare and writes none"),
        Unread(PKG + "ui/settings/fragments/InputPreferencesFragment.kt", "a screen fragment: it reads by keys its screens declare and writes none"),
        Unread(BACKUP_MANAGER, "the in-app backup, switched off at 2.0.1; its writes take their keys from the backup file"),
    ),
    beyond=("controller_config.json, the binds", "rom_data.json, the per-ROM settings"),
```

`tests/melonds_tree.py` defines `MARKED` (`class Stub(private val preferences: SharedPreferences)` in a package)
and `LISTENER` (a fragment's `preferenceManager.sharedPreferences?.registerOnSharedPreferenceChangeListener(this)`
line). Its `FILES` gains `android.SETTINGS` (the real file's last six lines: `enableFeaturePreview(...)`, a blank
line, the four includes) and a `class Stub` file in each non-app module (`common`, `masterswitch`, `rcheevos-api`),
since the sweep needs a source set in every included module. A fixture the tree already holds at an unread path
carries the marker in the real file's shape (`LISTENER` on the General fragment, a `SharedPreferences` field in
`HELPER_KT`); after the literal, `FILES.update({entry.path: MARKED for entry in melonds.SPEC.unread if entry.path
not in FILES})` gives each other unread path a stub. Add to `tests/test_scan_melonds.py`:

```python
def test_the_sweep_is_quiet_and_a_new_class_touching_preferences_is_a_scanner_problem():
    melonds.scan(tree())
    for entry in melonds.SPEC.unread:
        assert "sharedpreferences" in FILES[entry.path].lower(), entry.path
    files = dict(FILES)
    files[android.PKG + "impl/NewStore.kt"] = "class NewStore(private val preferences: SharedPreferences)\n"
    with pytest.raises(ScanError, match=r"impl/NewStore\.kt touches SharedPreferences"):
        melonds.scan(tree(files))
```

(WatermelonDS's `FILES` is built over `base.FILES`, so it inherits the settings file and melonDS's stubs; its own
comprehension adds the fork's.)

- [x] **Step 6: Run the tests**

Run: `uv run pytest -q tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_android.py tests/test_scan_apps.py`
Expected: 49 + 22 + 35 + 1 passed.

- [x] **Step 7: Offline runs on both clones**

Write `offline.py` in your scratch folder: for each app, build a `DictTree`-like tree over the clone (a `Tree`
subclass whose `read` opens the file and whose `paths` walks the clone with `os.walk`, skipping `.git`), run the
scanner, and print the key count and places; for melonDS also dump the stored-scan text with
`dump_stored(StoredScan("melonds", Source(melonds.SOURCE, "2.0.1", "5ec3648d68382dea9c17d6fbf02544e5c2c0afed"), scan.facts))`
and compare with `src/reap/data/apps/melonds.scan.json`.

Expected: WatermelonDS `129 keys in 9 places` with no ScanError (the sweep is quiet: every marked file in the
built sets of the four modules is parsed or listed); melonDS `60 keys in 7 places; byte-identical`. A ScanError
naming a file is a finding: report the file, don't add it blindly — the pre-flight listed the expected 28 and 17
marked files, and a file outside those lists is new information.

- [x] **Step 8: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-3-specs.md` with Step 7's lines and Step 1's branch. Run
`uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`: 735 passed, 1 skipped (730 + 5).

```bash
git add src/reap/scan/apps/watermelonds.py src/reap/scan/apps/melonds.py tests/melonds_tree.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py tasks/2026-10-16-scanner-sweep-task-3-specs.md
git commit -m "feat: melonDS's and WatermelonDS's scanners sweep their built source sets; the release receiver is a code file"
```

---

### Task 4: Re-accept, and the docs say the sweep is built

**Files:**
- Modify (generated by `accept`, Step 1): `src/reap/data/apps/watermelonds.scan.json`, `watermelonds.yaml`
- Modify: `docs/spec.md` (the Status paragraph), `docs/topics/scanning.md` ("Keeping up with releases": the sweep is
  built; the other places Step 3 names), `docs/architecture.md` (the `scan/apps/` row)
- Create: `tasks/2026-10-16-scanner-sweep-task-4-accept.md`

- [x] **Step 1: Scan and accept WatermelonDS (network)**

Run: `uv run python -m reap.scan apps scan watermelonds`
Expected: `watermelonds 0.8.0.rc2 (6f716d7) against the stored scan (0.8.0.rc2)` with `New (1):` naming
`me.magnum.melondualds_preferences.xml` `video_vulkan_fastpath_enabled` at `…ReleaseStateCommandReceiver.kt:108`,
and nothing Gone or Changed. Then `uv run python -m reap.scan apps accept watermelonds`: `accepted 0.8.0.rc2
(6f716d7): 129 keys in 9 places`. Then `… scan watermelonds --reviewed`: reproduces; `… scan watermelonds`: No
change. If the pack's pick has moved to a newer release, record what you got in the task file and follow the
WatermelonDS plan's Task 4 Step 1 rule (one round of fixing, then stop and report).

The pack's pick moved to `0.8.0.rc3` during the run, so `accept` (newest release only) couldn't store rc2: by the
user's choice, the stored scan was regenerated at the reviewed `6f716d7` through `appdata.save_stored`, 129 keys in
9 places, and `scan watermelonds --reviewed` reproduces; `watermelonds.yaml` is unchanged.

- [x] **Step 2: melonDS and the other three**

Run `uv run python -m reap.scan apps scan melonds --reviewed`: reproduces. Run `--reviewed` for `retroarch`,
`esde` and `ppsspp`: each reproduces.

- [x] **Step 3: Docs**

`docs/spec.md`, Status paragraph: "and the nightly run and the sweep in [Maintenance](#maintenance), are not built
yet" becomes "and the nightly run in [Maintenance](#maintenance), are not built yet" (the sweep is).

`docs/topics/scanning.md`, "Keeping up with releases": the sentence "The run and the sweep below are specified
and not yet built." becomes "The run is specified and not yet built; the sweep is built, in the Android readers."
The "Starting facts" WatermelonDS row says the scanner reads the receiver as a code file (it stays a route
candidate, not a place). "Running it" states the `git` floor; "The app scan" step 4 names a sweep's one-go fetch
that leaves a file missing as a scanner problem; the sweep paragraph names its other loud cases (a getter in an
opened file, an `include` it can't read, a module with no source set). `docs/architecture.md`'s `scan/apps/` row
gains ", and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed,
and fails on a build it can't follow" after "the build)".

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`.

- [x] **Step 4: Task file, whole suite, commit**

Write `tasks/2026-10-16-scanner-sweep-task-4-accept.md` with every command's output line. Run `uv run pytest -q`
and `uv run --isolated --python 3.11 pytest -q`: 735 passed, 1 skipped (Task 3's count).

```bash
git add docs/spec.md docs/topics/scanning.md docs/architecture.md tasks/2026-10-16-scanner-sweep-task-4-accept.md
git commit -m "docs: the sweep is built; the other scans reproduce; WatermelonDS's re-accept waits on the pack's move to 0.8.0.rc3"
```

(WatermelonDS's two data files go into the commit of Step 1's re-accept, once it runs.)

---

### The final fix wave

The whole-branch review's rulings, applied by one implementer in one commit; each item, with what changed and the
output lines, is in `tasks/2026-10-16-scanner-sweep-task-5-final-wave.md`.

- [x] **Step 1: Code.**
  - `android.scan` calls `tree.paths()` before its first read when the `Spec` has markers, so a sweeping
    scanner's one-go fetch comes before any file is read.
  - `sweep` checks the build first, each problem on its own, and `includeBuild(` joins its loud cases
    (`settings.gradle.kts: includeBuild is a composite build this scanner can't sweep`). Then it collects every
    marked file the `Spec` neither parses nor lists, and every getter or setter in an opened file, into one
    ScanError, a line each with the line number of its first mark or call; the message names the marker that
    matched. Tests: the old messages take `path:line`, and two new tests (two unlisted files and an opened
    getter in one error; `includeBuild`).
  - melonDS reads `SettingsBackupManager.kt` as `CodeFile(BACKUP_MANAGER, skip=("restore",))` instead of Task 3
    Step 1's unread entry: its scan stays byte-identical at `2.0.1`, and a key a later release names there is
    read or loud, never silent. `BACKUP_MANAGER` moves to `android.py` and both apps import it; melonDS's
    made-up tree gains the file, with a test.
  - RetroArch's `BEYOND` names the Android frontend's private SharedPreferences. The fork's General fragment's
    reason names `ra_hardcore_enabled`; both apps' helper reason is "reads any bound element and writes picks
    through the element's key; names no key".
- [x] **Step 2: Docs.** scanning.md: the triage table has a row for each loud case; the `git` floor is 2.45
  (`--no-lazy-fetch`), with `--refetch`'s 2.36; step 4's scanner problems name the sweep's findings and a one-go
  fetch that fails; the sweep paragraph names every build case and says the sweep reports every file in one go;
  the residual names a class that reaches preferences without the mark. spec.md's Maintenance promise is about the
  files that bear the mark. architecture.md's git row names the runner that swallows the refetch.
- [x] **Step 3: Run.** The scanner, git, docs-terms and architecture tests; both offline runs
  (`melonds: 60 keys in 7 places; byte-identical`, `watermelonds: 129 keys in 9 places`); the whole suite on both
  Pythons, 738 passed, 1 skipped.

## After the run

- Copy the uncommitted `tasks/` and `plans/` files to the main checkout; ask the user before removing the
  worktree. Merging needs the user's word.
- Next: plan 3, the nightly run (the workflow, one issue per app and release, the triage prompt), which needs the
  user's decisions on the repository, the token and the issue format.
- Parked, unchanged: the DI-wiring pin (now visible as three `unread` entries per app); parsing screen fragments; a
  DataStore marker; the deferred reader minors in `tasks/2026-10-16-watermelonds-scanner-run.md`; a submodule
  gitlink inside a built source set, which the sweep passes over silently (`ls-tree -r` lists the gitlink, not
  its files): both apps' submodules are native code today (WatermelonDS's under `app/src/main/cpp`;
  `melonDS-android-lib` sits at the root, in no included module).
