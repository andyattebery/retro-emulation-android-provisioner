# impl-05 task 2: reap.scan's git cache and release rules

## Status: Done
Started: 2026-10-14 15:03 CDT · Updated: 2026-10-14 15:28 CDT
Built (`efe23c2`), then review round 1: `fetch(url, ref, commit)` keyed on the commit, `read` gives text only
for a blob and says when nothing was fetched. Whole suite 421 passed, 2 skipped on 3.13 and 3.11.

## Goal

Task 2 of impl-05, run as a subagent on branch `impl-05-app-scan`: `ScanError` in `src/reap/errors.py`,
the layer-3 unit `reap.scan` with `scan/gitcache.py` (bare, blob-less git caches under `var/sources/`)
and `scan/release.py` (`Release`, `highest_tag`, `tag_release`), `tests/test_scan_git.py`, and
`docs/architecture.md` (layer 3 row, Modules row). Brief:
`.superpowers/sdd/2026-10-13-impl-05-app-scan/task-2-brief.md`. Task 3 (RetroArch's scanner) consumes it.

## Decisions

- Code and tests were copied from the brief's code blocks by line range, not retyped, and `diff`ed
  against the brief afterwards: identical. No rulings change this task.
- No topic-doc edit: scanning.md's fetch rules (shallow, `--filter=blob:none`, nothing checked out, a
  cached commit isn't fetched again) are what the code does. The `local` directory for a URL with no
  host (`file://`, used only by the tests) isn't a doc claim, so it stays out of scanning.md.
- First round: the moved-tag case was left as the brief had it. Superseded by the review ruling below.
- Review ruling (controller): `fetch(url, ref, commit)` is keyed on the commit `ls-remote` reported, not
  on the ref. Why: keyed on the ref, a tag moved upstream kept returning the old commit while `tags()`
  reported the new one, so Task 5's `accept` would record a stale commit, `--reviewed` would fail, and
  re-running `accept` would record it again; only deleting `var/sources/` by hand got out. Now: commit in
  the cache -> return it, no fetch; else fetch `+ref:ref` with `--no-tags`, and a ref that no longer
  names `commit` is a `ScanError` (it moved between listing and fetching).
- `--no-tags` (ruling): probed, without it fetching `v2` also wrote `refs/tags/nightly` (same commit),
  a ref nobody asked for.
- The cache check is `git --no-lazy-fetch cat-file -e <commit>^{commit}`, not the ruling's bare
  `cat-file -e`. Probed: once the cache holds one fetch it has a promisor remote, and a bare `cat-file -e`
  of a commit it lacks lazily runs `git fetch <url> --filter=blob:none --stdin` with no depth, which
  pulls that commit's whole history (trees), succeeds, and skips both the shallow fetch and the moved-ref
  check. `--no-lazy-fetch` (git 2.45+; 2.56.0 here) makes it fail instead. On older git the flag is
  rejected, which falls through to fetching every time: correct, slower.
- Review ruling: `read` returns text only for a `blob` entry whose name is the path asked for; a tree, or
  nothing, is None. The name check also covers `dir/`, which `ls-tree` answers with the directory's
  children.
- Review ruling: `read` on a source with no cache raises "hasn't been fetched" instead of the
  `FileNotFoundError` for the missing `cwd` turning into "git isn't installed". Done by checking the
  cache's `HEAD` in `read`, the only caller that runs git in a directory it doesn't create.

## Progress

- 2026-10-14 15:03 CDT: `tests/test_scan_git.py` from the brief. RED: collection error,
  `ImportError: cannot import name 'ScanError' from 'reap.errors'` (the brief expected
  `No module named 'reap.scan'`; the `ScanError` import comes first in the file, so it fails there).
- 2026-10-14 15:04 CDT: `ScanError`, `scan/__init__.py` (empty), `scan/gitcache.py`, `scan/release.py`
  from the brief: 6 passed. `test_architecture.py` then failed (`reap.scan` missing from the layer
  table), as it should; architecture.md's layer 3 row and Modules row added: 3 passed.
- 2026-10-14 15:04 CDT: whole suite 418 passed, 2 skipped on 3.13 and on 3.11 (`--isolated`, Python
  3.11.17).
- 2026-10-14 15:05 CDT: probe on a scratch repository: after `fetch`, every blob is missing and the
  cache is shallow, with the URL recorded as a promisor remote (`partialclonefilter=blob:none`); one
  `read` downloads that one blob and leaves the other missing. The module docstring's claim holds.

- 2026-10-14 15:13 CDT: review findings received, with the controller's ruling (see Decisions).
- ~2026-10-14 15:26 CDT (from a `GIT_TRACE` line): probes on scratch repositories. A bare `cat-file -e`
  of a missing commit in a cache with a promisor remote ran a lazy `git fetch ... --filter=blob:none
  --stdin` and succeeded; `git --no-lazy-fetch cat-file -e` made no fetch and exited 128. Fetching `v2`
  without `--no-tags` also wrote `refs/tags/nightly`.
- 2026-10-14 15:28 CDT: tests changed and added (9 in all). RED with only `fetch`'s signature changed:
  5 failed, each on the old behaviour (`nightly` fetched along; `read('dir')` gave the tree listing;
  "git isn't installed" instead of "hasn't been fetched"; the moved tag returned the old commit; no
  `ScanError` for a tag moved mid-fetch). GREEN: 9 passed. Mutation check: dropping `--no-lazy-fetch`
  fails the moved-tag test (`assert 1 == 2` fetches). scanning.md step 2 gains the moved-ref rule.
  `tests/test_scan_git.py tests/test_architecture.py` 12 passed; whole suite 421 passed, 2 skipped on
  3.13 and 3.11.

## Open / blocked

- `read` of a commit the cache never fetched, in a cache that does exist, still lazily fetches that
  commit with its whole history (trees, no blobs) through `ls-tree`; no caller does this (Task 5 reads
  only what `fetch` returned). Reported to the controller, not changed.
