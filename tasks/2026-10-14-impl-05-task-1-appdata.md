# impl-05 task 1: reap.appdata, the stored scan and the mapping

## Status: Done
Started: 2026-10-14 14:47 CDT · Updated: 2026-10-14 14:59 CDT
`reap.appdata` built test-first and committed on the branch, then the review round's three fixes; whole
suite 412 passed, 2 skipped on 3.13 and 3.11 (baseline 389 + the 23 new tests).

## Goal

Task 1 of impl-05, run as a subagent on branch `impl-05-app-scan`: `src/reap/appdata.py` (the closed
schema of the stored scan, reading and writing it deterministically, the mapping and its `reviewed`
line) and `tests/test_appdata.py`, plus `docs/architecture.md` (layer 1, Modules, "Where revision 2
plugs in"). Brief: `.superpowers/sdd/2026-10-13-impl-05-app-scan/task-1-brief.md`. Later tasks (git
cache, RetroArch's scanner, compare, `reap-scan`) build on it.

## Decisions

- Code and tests were copied from the brief's code blocks by line range, not retyped, then the
  controller's rulings were applied on top.
- Fields follow the brief's code, not its Interfaces prose: `Facts.keys`, `Mover.by` (ruling 1).
- The `reviewed:` regex is `^reviewed:[ \t]*(?:([^\s#].*)|#.*)?$`, not the ruling's suggested
  `^reviewed:[ \t]*([^\s#].*)?$`. A probe showed the suggested one doesn't match `reviewed: # later` at
  all, so `save_reviewed` would prepend a second `reviewed:` line, and PyYAML keeps the last duplicate
  key: the old block would win silently. The one used matches the line with no group 1, so it's refused
  like block style.
- A `values` entry with no label is dumped as `{"value": ...}`, without `label` (`_drop_none`), not with
  `label: null`. scanning.md says what the code does.
- The module docstring claimed "a hand edit fails at once"; narrowed with the doc (ruling 2).
- "shared setting" -> "setting" in `Mapping.uses` and the route `ConfigError`; tests named
  `..._stored_scan_...` (ruling 5). The loop variable `setting` in `Facts.__post_init__` (it holds a
  `Key`) is left as the brief has it.
- Review round (controller's ruling): `save_reviewed` parses the text it is about to write and writes
  only if it gives the new `reviewed` and every other top-level value as before; otherwise
  `ConfigError` and the file is untouched. The regex stays as the line finder; the re-parse is the guard,
  because a line finder can't see a flow mapping wrapped over lines or a key spelled `"reviewed":` /
  `reviewed :` (those got a second `reviewed:` prepended, and PyYAML keeps the later duplicate, so the
  old value won silently).
- Review round: `Mover` takes both `file` and `key` or neither (a lone one was accepted and dumped).
- Review round: one `_read_mapping` for `load_mapping` and `save_reviewed`, catching `UnicodeDecodeError`.
  `load_stored` already caught it (it's a `ValueError`); the test covers all three readers.
- Commit trailer names Opus 5.5, the model that wrote it (repo convention), not the "Fable 5.1" the
  dispatch text gave.

## Progress

- 2026-10-14 14:48 CDT: `tests/test_appdata.py` from the brief, renamed per ruling 5, plus
  `test_a_reviewed_followed_by_a_comment_is_refused`. RED: collection error,
  `ModuleNotFoundError: No module named 'reap.appdata'`.
- 2026-10-14 14:48 CDT: `src/reap/appdata.py` from the brief, verbatim: 17 passed, the new comment test
  failed (`DID NOT RAISE ConfigError`).
- 2026-10-14 14:49 CDT: rulings 2, 3, 5 applied in code: 18 passed. scanning.md (rulings 2, 4) and
  architecture.md (step 5, ruling 6) edited; `test_architecture.py` and `test_docs_terms.py` 4 passed.
- 2026-10-14 14:50 CDT: whole suite 407 passed, 2 skipped on 3.13 and on 3.11 (`--isolated`, Python
  3.11.17). Committed `963a58b`.
- 2026-10-14 14:58 CDT: review findings. 4 tests added (5 items): RED, 5 failed (3 `DID NOT RAISE
  ConfigError`, 1 `DID NOT RAISE ValueError`, 1 uncaught `UnicodeDecodeError`).
- 2026-10-14 14:59 CDT: fixes in `appdata.py`. `tests/test_appdata.py tests/test_architecture.py` 26
  passed; whole suite 412 passed, 2 skipped on 3.13 and 3.11.

## Open / blocked

- I2 from the pre-flight ("accept the app again" is a dead end while `load_stored` refuses the file)
  is unchanged here; the messages are the brief's. It's for Task 5's `accept`.
