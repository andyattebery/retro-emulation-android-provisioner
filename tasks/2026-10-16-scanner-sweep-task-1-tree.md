# scanner-sweep task 1: `Tree`, what a scanner reads from; the cache lists and fetches a commit's files

## Status: Done
Started: 2026-10-16 23:00 CDT · Updated: 2026-10-16 23:17 CDT
Every scanner's `scan` takes a `Tree`; `GitCache` has `paths` (a text prefix, as `DictTree`) and `fetch_files`
(with `--no-filter`, P-1; a guard for a never-fetched source; an error when files are still missing after it);
`reap-scan` builds a `GitTree` per scan. The scanner and CLI tests pass at the same count as before (238), so no
scanner's behaviour changed; whole suite 716 passed, 1 skipped on 3.13 and 3.11 after the review's fix round.
Committed on `scanner-sweep` with this file (`f4e1ea9`, then the fix round).

## Goal

Task 1 of the scanner-sweep plan, run as a subagent on branch `scanner-sweep`: every scanner's `scan` takes a
`Tree` (`read`, `paths`, the paths read) instead of a bare `read` function; `GitCache` gains `paths` and
`fetch_files`; `reap.scan.cli` builds a `GitTree` per scan. No scanner's behaviour changes, so the five stored
scans reproduce (their test suites are the offline check). Brief: the plan's Task 1 section (SDD workspace
`task-1-brief.md`), with the controller's rulings (`task-1-rulings.md`): R-2 (architecture.md's Testing-seams
"app source" row; cli.py drops `Callable`), P-1 (`fetch_files` fetches with `--no-filter`), P-2 (android.py's
module docstring says `scan(spec, tree)`), the melonDS test's old message, the counts (715 passed, 1 skipped).

## Decisions

- **`fetch_files` fetches with `--no-filter` (P-1), re-verified here, not taken on trust:** a scratch script
  (not kept) made a one-commit repository, fetched it blob-less through `GitCache.fetch`, then ran the brief's
  `fetch --refetch` with and without `--no-filter`. Without it, 2 blobs were still missing after the refetch;
  with it, 0. Both left `remote.<url>.partialclonefilter blob:none` in the cache's config, which is what
  `--refetch` inherits. git 2.56.0.
- **Beyond the brief's literal text, three small choices:**
  - `_run_scanner`'s new `release` parameter is typed `Release` (imported beside `tag_release`), since every
    caller passes one and `GitTree` reads its `ref`; the brief gave no annotation.
  - The esde and ppsspp `tree()` helpers' docstrings said they return "`read`" / "read()"; they now say "A
    `DictTree`", or they would describe the closure that's gone. The many test locals named `read` that hold a
    tree (`read = edit(...)`) keep their name: renaming them is beyond the brief, and a `Tree` is callable.
  - `tests/test_scan_cli.py`'s `no_keys` fake scanner still calls its argument as `read("VERSION")`; the brief
    names only `scan_settings_txt` to change, and a `Tree` is callable, so it works unchanged.
- **A `paths` prefix is text, not a git pathspec, in both trees (review fix round).** As first built (the
  brief's `ls-tree ... -- <prefix>`), `GitCache.paths` and `DictTree.paths` agreed only on a prefix ending in
  `/`: a scratch check (not kept) on a local repository gave, for `"dir"`, `dir/…` from git but `dir/…` and
  `dir2/…` from `DictTree`, and for `"di"` nothing from git and three files from `DictTree`; the brief's
  rationale for the `startswith` filter ("keeps `dir/` from matching `dir2/`") was wrong, since the pathspec
  already did and the filter removed nothing. The controller ruled the pathspec dropped: `ls-tree` lists the
  whole tree and `startswith` is the one meaning. The same check afterwards: all seven prefixes (`""`, `dir/`,
  `dir`, `di`, `dir/sub/`, `a.txt`, `nothing/`) give the same list from both.
- **`fetch_files` fails loudly (review fix round):** after its fetch it lists the commit's missing objects
  again, and any left is `ScanError("<url>: the files of <commit7> didn't arrive")`, so a fetch that brings no
  blobs (P-1's shape) or a moved ref can't leave a sweep on one download per read without saying so. A
  never-fetched source is `"... hasn't been fetched, so there's nothing to list"` (the controller's wording),
  not "git isn't installed" from the missing `cwd`. The two `rev-list` calls share `_missing`. Through the CLI,
  this error comes from inside `scanner.scan` (the first `paths()`), so `reap-scan apps scan` reports it as a
  scanner problem, as it already does for a lazy read whose `git show` fails.
- **End to end over a real cache** (scratch, not kept): a `GitTree` over a `GitCache` on a local repository read
  `a.txt` with 2 blobs still missing, then `paths("dir/")` gave `["dir/b.txt"]` (not `dir2/c.txt`), and after
  it 0 blobs were missing; `reads` held `a.txt` only.

## Progress

- ~2026-10-16 23:00 CDT: Steps 1–2: `tests/test_scan_tree.py` as the brief gives it; `uv run pytest -q
  tests/test_scan_tree.py` failed at collection, `ModuleNotFoundError: No module named 'reap.scan.tree'`.
- ~2026-10-16 23:00 CDT: Steps 3–4: `src/reap/scan/tree.py` as the brief gives it; `uv run pytest -q
  tests/test_scan_tree.py` 3 passed.
- 2026-10-16 23:01 CDT: Steps 5–6: the two git-cache tests appended to `tests/test_scan_git.py`; `uv run pytest -q
  tests/test_scan_git.py` 2 failed, 9 passed, with `AttributeError: 'GitCache' object has no attribute 'paths'`
  and `... 'fetch_files'`.
- 2026-10-16 23:01 CDT: Steps 7–8: `GitCache.paths` and `fetch_files` after `read`, the fetch with `--no-filter`
  and a docstring sentence saying why (P-1); the module docstring's last sentence names the one-go fetch.
  `uv run pytest -q tests/test_scan_git.py` 11 passed.
- ~2026-10-16 23:02 CDT: before Step 9, the Step 10 command on the unchanged scanners: 238 passed (baseline).
- ~2026-10-16 23:04 CDT: Step 9: the five scanners and `android.scan` take a `Tree` (`read = tree.read` first in
  the four bodies that read; melonDS and WatermelonDS pass the tree on); `Callable` dropped from retroarch,
  esde, melonds and watermelonds (ppsspp's `_condition_in` and android's `Reader` still use it); android.py's
  module docstring says `scan(spec, tree)` (P-2); the package docstring as the brief gives it. cli.py: `_reader`
  gone, `_run_scanner(name, scanner, cache, release, commit)` builds a `GitTree`, its three callers pass
  `release`, `Callable` dropped (R-2). The six test helpers return `DictTree(files)`;
  `test_a_missing_file_is_a_scanner_problem` (melonDS) matches `SramProvider.kt isn't in the source`; a grep of
  the six files for `is missing"`, `isn't in the source at this commit` and `: no such file` finds nothing.
  `FakeCache` has `paths` and a no-op `fetch_files`; `scan_settings_txt(tree)` reads with `tree.read`.
- ~2026-10-16 23:04 CDT: Step 10: the brief's command, 238 passed, the baseline count.
- ~2026-10-16 23:05 CDT: Step 11: architecture.md's `scan/tree.py` Modules row and Testing-seams "app source" row
  (R-2); scanning.md "The app scan" step 2's bullet. `uv run pytest -q tests/test_docs_terms.py
  tests/test_architecture.py` 4 passed.
- ~2026-10-16 23:05 CDT: Step 12: `uv run pytest -q` 715 passed, 1 skipped; `uv run --isolated --python 3.11
  pytest -q` 715 passed, 1 skipped.
- 2026-10-16 23:07 CDT: committed `f4e1ea9`; report written; handed back.
- 2026-10-16 23:16 CDT: review fix round (four Minor findings the controller pulled in). Tests first: one
  assertion each in `test_reading_a_source_that_was_never_fetched_is_a_scan_error` (`fetch_files` raises
  "hasn't been fetched") and `test_paths_lists_the_files_under_a_prefix_at_a_commit` (`"di"` gives
  `["dir/b.txt"]`), and a new `test_fetch_files_that_bring_nothing_is_a_scan_error` (a runner that swallows the
  `--refetch` fetch). `uv run pytest -q tests/test_scan_git.py`: 3 failed, 9 passed (actual message "git isn't
  installed, and reap-scan needs it"; `assert [] == ['dir/b.txt']`; `DID NOT RAISE ScanError`). Then
  `gitcache.py`: the pathspec dropped and `paths`' docstring says the prefix is text; `fetch_files`' guard, its
  check after the fetch, `_missing`. scanning.md step 2: a commit in the cache isn't fetched again, except that a
  sweeping scanner fetches its files once, and a fetch that leaves one missing stops the scan with an error.
  `uv run pytest -q tests/test_scan_git.py tests/test_scan_tree.py tests/test_docs_terms.py` 16 passed;
  `uv run pytest -q` 716 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q` 716 passed, 1 skipped.
- 2026-10-16 23:17 CDT: the new test's `match` wraps the message in `re.escape` (the `file://` URL is a temp
  path, and its `.` would be a regex wildcard). Covering tests 16 passed; whole suite again 716 passed, 1 skipped
  on 3.13 and on 3.11.

## Open / blocked

- Nothing.
