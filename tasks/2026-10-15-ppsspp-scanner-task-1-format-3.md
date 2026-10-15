# ppsspp-scanner task 1: stored scan format 3, RetroArch and ES-DE re-accepted

## Status: Done
Started: 2026-10-15 13:16 CDT · Updated: 2026-10-15 13:33 CDT
Format 3 built test-first, RetroArch and ES-DE re-accepted (each a 1-line diff), review fix round 1 done;
whole suite 547 passed, 2 skipped on 3.13 and 3.11; committed on `ppsspp-scanner` with this file.

## Goal

Task 1 of the ppsspp-scanner plan, run as a subagent on branch `ppsspp-scanner`: widen the stored scan's
schema to `format` 3 in `reap.appdata` (type `binding`, `Key.written_as`, `Key.per_game`,
`Place.keeps_foreign`, `Mover.to`, `ListRule.count` may be `null`), report the new fields in
`reap.scan.compare`, let `reap.scan.release.highest_tag` read a missing optional group as 0, update
`docs/topics/scanning.md`, `writing.md` and `settings.md`, and re-accept RetroArch's and ES-DE's stored
scans at the new format. Brief: the Task 1 section of `plans/2026-10-15-ppsspp-scanner.md`, plus the
controller's six rulings in the dispatch.

## Decisions

- Code and tests are the brief's blocks, applied verbatim, with the controller's rulings on top: I-1
  (`place_json` imported in `tests/test_appdata.py`), I-2 (the two "another format" tests turn 3 into 2,
  so `tests/test_scan_cli.py` is committed too), I-5 (eleven new tests, so 543 expected), M-2 (the "Where
  it is now" sentence names the folders as "among them"), doc text wrapped to each file's width.
- writing.md's "Android 12+" bullet sits under "Files that don't exist yet", not "The settings step" as
  the brief says; it is the file's only "Android 12+", so that is the one changed.
- The brief's pre-wrapped writing.md paragraph had a 111-column line; rewrapped to the file's ~105.
- scanning.md's Starting facts row for PPSSPP still says "Android 12+ has no default memstick". Left: the
  plan's Task 3 replaces that row.
- Fix round 1 (controller's ruling): the shared-path check skips `base: none` rather than checking only
  config files, because two config files at `none` would still collide under the latter; and it keys
  `(base, path) -> {keys_from: place}`, so a third place on a path is compared with every earlier one, not
  only the first. A `to` naming its own place or `none` gets its own message, so the unknown-name message
  (and its test) stay as they were. No doc sentence became false, so no doc changed.

## Progress

- 2026-10-15 13:16 CDT: baseline `uv run pytest -q`: 532 passed, 2 skipped.
- 2026-10-15 13:17 CDT: Step 1 tests written. Step 2 RED: `uv run pytest -q tests/test_appdata.py
  tests/test_scan_compare.py tests/test_scan_release.py` stopped at collection, `TypeError:
  Place.__init__() got an unexpected keyword argument 'keeps_foreign'` in `tests/test_appdata.py`; run
  without it, `tests/test_scan_compare.py tests/test_scan_release.py` gave 3 failed, 13 passed (the compare
  test on `keeps_foreign`, both release tests on `int()` of `NoneType`).
- 2026-10-15 13:18 CDT: Steps 3–4 in `appdata.py`, `compare.py`, `release.py`. Step 5 GREEN: the six
  focused files, 145 passed.
- 2026-10-15 13:20 CDT: Steps 6–7 (scanning.md items 1–12 with M-2's ending, writing.md's four edits,
  settings.md's bullet), wrapped to ~105 columns. Step 8: `tests/test_docs_terms.py
  tests/test_architecture.py` 4 passed.
- 2026-10-15 13:20 CDT: Step 9 (network). `uv run reap-scan apps accept retroarch`, exit 0:
  `retroarch: the stored scan can't be read, so it's replaced as if there were none: …/retroarch.scan.json:
  stored scan format 2, not 3; accept the app again` then `retroarch: accepted v1.22.2 (69a4f0e): 5541 keys
  in 17 places`. `uv run reap-scan apps accept esde`, exit 0: the same note for `esde.scan.json`, then
  `esde: accepted v3.5.0 (50e4b60): 204 keys in 6 places`. `uv run reap-scan apps scan retroarch
  --reviewed`, exit 0: `retroarch v1.22.2: reproduces the stored scan`; `... esde --reviewed`, exit 0:
  `esde v3.5.0: reproduces the stored scan`. `git diff --stat src/reap/data/apps/`: `2 files changed, 2
  insertions(+), 2 deletions(-)`, each file's `"format": 2,` → `"format": 3,` and nothing else. Neither
  mapping's `reviewed` line changed.
- 2026-10-15 13:21 CDT: Step 10: `uv run pytest -q` 543 passed, 2 skipped; `uv run --isolated --python
  3.11 pytest -q` 543 passed, 2 skipped (532 + 11). No warnings.
- 2026-10-15 13:22 CDT: self-review of the diff. The new `Facts` checks hold on the stored case set:
  RetroArch's 11 file places and ES-DE's 2 share no (base, path) (both accepts passed). Two edge cases
  found by probing, left as the brief's code (Open).
- 2026-10-15 13:33 CDT: review fix round 1, committed after `2e506b7`. Three findings fixed in
  `src/reap/appdata.py`: the shared-path check skips `none` and compares each place with every earlier one
  on its path; a `first_run` mover's `to` may not name its own place or `none`; `keeps_foreign` must be a
  bool. Four tests added to `tests/test_appdata.py`. RED: with HEAD's `appdata.py` in place,
  `uv run pytest -q tests/test_appdata.py` gave 4 failed, 38 passed (the four new tests). GREEN:
  `uv run pytest -q tests/test_appdata.py tests/test_scan_cli.py tests/test_scan_retroarch.py
  tests/test_scan_esde.py` 133 passed. Both `--reviewed` scans still reproduce. Whole suite: `uv run
  pytest -q` 547 passed, 2 skipped; `uv run --isolated --python 3.11 pytest -q` 547 passed, 2 skipped.

## Open / blocked

- Both edge cases found in self-review (picked files at `none` refused; `to` naming its own place) are
  closed by fix round 1. Nothing open.
