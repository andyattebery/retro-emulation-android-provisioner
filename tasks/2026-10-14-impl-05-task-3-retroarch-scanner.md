# impl-05 task 3: RetroArch's scanner

## Status: Done
Started: 2026-10-14 15:33 CDT · Updated: 2026-10-14 15:34 CDT
Built and committed with both rulings applied. Whole suite 447 passed, 2 skipped on 3.13 and 3.11.

## Goal

Task 3 of impl-05, run as a subagent on branch `impl-05-app-scan`: `reap.scan.apps` (`SCANNERS`) and
`reap.scan.apps.retroarch` (`SOURCE`, `newest(cache)`, `scan(read) -> Scan`), the tests in
`tests/test_scan_retroarch.py` on a made-up tree, and the Modules row in `docs/architecture.md`. Brief:
`.superpowers/sdd/2026-10-13-impl-05-app-scan/task-3-brief.md`. Tasks 5 (CLI) and 6 (the real scan) build
on it.

## Decisions

- Code and tests come from the brief's code blocks, copied by line range, not retyped. The controller's
  rulings are the only changes:
  1. the unguarded `next()` for the end of `key_strings` gets a default and a `ScanError` naming the file,
     with a test on a tree where the terminator is missing (pre-flight M2);
  2. scanning.md's `secret` line gains "a user name", since `_SECRET` matches `_username` (pre-flight M4);
  3. names follow the committed `appdata.py` (`Facts.keys`, `Mover.by`), not the brief's Interfaces prose.

- The guard's message, "input_remapping_save_file's key_strings never closes", follows the neighbouring
  lookups' form (file, then function). Only that spot was guarded: every other `next()` in the module has a
  default, and `calls[0]` in `_other_keys` can't be empty (each list is created with its first call).
- No other topic-doc edit: the module's claims (17 places, the overrides and remaps, the release rule) are
  what scanning.md already says. architecture.md gets the Modules row; the layer table already holds
  `reap.scan`, and `reap.scan.apps` imports only `reap.appdata`, `reap.errors` and `reap.scan` itself.

## Progress

- 2026-10-14 15:33 CDT: `tests/test_scan_retroarch.py` from the brief (25 tests) plus one for ruling 1
  (a tree whose `key_strings` has no `};`). RED: collection error,
  `ModuleNotFoundError: No module named 'reap.scan.apps'`.
- 2026-10-14 15:33 CDT: `scan/apps/__init__.py` and `scan/apps/retroarch.py` copied verbatim from the
  brief: 25 passed, 1 failed, the new test, with `StopIteration` at the unguarded `next()`. Ruling 1
  applied (`next(..., None)` and a `ScanError`): 26 passed. `diff` against the brief's blocks: the
  `__init__.py` is identical; `retroarch.py` and the tests differ only by ruling 1.
- 2026-10-14 15:33 CDT: architecture.md Modules row; scanning.md's `secret` line gains "a user name"
  (ruling 2).
- 2026-10-14 15:34 CDT: on the made-up tree, `where` has exactly build, version, input, the 17 places and
  the 1027 keys (1047 entries), none missing or extra. Whole suite 447 passed, 2 skipped on 3.13 and on
  3.11 (`--isolated`, Python 3.11.17).

## Open / blocked

- Nothing. The real-source scan (4273 keys in 17 places, from the pre-flight) is Task 6's to re-run.
