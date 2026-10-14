# impl-05 task 2: reap.scan's git cache and release rules

## Status: Done
Started: 2026-10-14 15:03 CDT · Updated: 2026-10-14 15:05 CDT
`ScanError`, `reap.scan.gitcache` and `reap.scan.release` built test-first from the brief and committed on
the branch; whole suite 418 passed, 2 skipped on 3.13 and 3.11 (412 + the 6 new tests).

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
- The moved-tag case (a tag moved upstream after it was cached is scanned at the cached commit, because
  `fetch` returns the cached ref first) is left as the brief has it; it's Task 5's concern.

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

## Open / blocked

- `read(url, commit, "some/dir")` returns git's tree listing (`"tree <sha>:dir\n\nb.txt\n"`), not None,
  because `ls-tree` lists a directory too. Scanners read named files, so it's only a note for Task 3+.
