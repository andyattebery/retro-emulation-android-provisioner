# ppsspp-scanner task 1: stored scan format 3, RetroArch and ES-DE re-accepted

## Status: Done
Started: 2026-10-15 13:16 CDT · Updated: 2026-10-15 13:22 CDT
Format 3 built test-first, RetroArch and ES-DE re-accepted (each a 1-line diff), whole suite 543 passed, 2
skipped on 3.13 and 3.11; committed on `ppsspp-scanner` with this file.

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

## Open / blocked

- `Facts`' shared-path check also covers picked files: two picked file places (no format, `keys_from`
  None) at `Alternative("none")` share `none/None` with the same `keys_from` (None) and are refused
  (`place hdd_image: shares none/None with bios_image ...`, probed). No stored app has one; Xemu's three
  picked files would. Restricting the check to config files (`place.format is not None`) would keep
  PPSSPP's case. Brief's code, left for the controller.
- A `first_run` mover's `to` may name its own place (`to: m` on place `m` is accepted, probed); the Global
  Constraints say "a base or another place". Brief's code, left for the controller.
