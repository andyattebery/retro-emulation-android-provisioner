# melonds-scanner task 1: stored scan format 5, RetroArch, ES-DE and PPSSPP re-accepted

## Status: Done
Started: 2026-10-16 00:35 CDT · Updated: 2026-10-16 02:14 CDT
Format 5 built test-first, RetroArch, ES-DE and PPSSPP re-accepted (each a 1-line diff); whole suite 615
passed, 1 skipped on 3.13 and 3.11; committed on `melonds-scanner` with this file (`dc81358`). Reviewed with
no fix round; the three points left open were closed by later commits (Open).

## Goal

Task 1 of the melonds-scanner plan, run as a subagent on branch `melonds-scanner`: widen the stored scan's
schema to `format` 5 in `reap.appdata` (`when: in_roms`, a picker or first_run mover's `needs`, a `bios`
folder's `holds` of `BiosFile`s), report `holds` in `reap.scan.compare`, update `docs/topics/scanning.md`
(`picker_uri` redefined, the `preferences` elements) and `writing.md`, and re-accept RetroArch's, ES-DE's
and PPSSPP's stored scans at the new format. Brief:
`.superpowers/sdd/2026-10-15-melonds-scanner/task-1-brief.md`, plus the controller's three rulings in the
dispatch.

## Decisions

- Code, tests and doc text are the brief's, applied verbatim, with the controller's three rulings on top:
  the `sram` line in `test_the_stored_scan_is_laid_out_for_diffs` ends with no comma (it sorts last); the
  `first_run` bullet's insertion spans a line wrap and is rewrapped; the formats sentence's `preferences`
  code span gets its opening backtick back.

## Progress

- 2026-10-16 00:35 CDT: baseline `uv run pytest -q`: 611 passed, 1 skipped.
- 2026-10-16 00:36 CDT: Step 1 tests written (ruling 1 applied: the `sram` line ends `}]}]}'`). Step 2
  RED: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_cli.py` stopped
  at collection, `ImportError: cannot import name 'BiosFile' from 'reap.appdata'` in `test_appdata.py`
  and `test_scan_compare.py`; `uv run pytest -q tests/test_scan_cli.py` alone gave 1 failed, 16 passed
  (`test_accept_again_replaces_a_stored_scan_in_another_format`: `assert 0 == 1`, the format-4 file still
  loaded).
- 2026-10-16 00:37 CDT: Steps 3–4 in `appdata.py` and `compare.py`, the brief's code verbatim. Step 5:
  `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_cli.py
  tests/test_scan_retroarch.py tests/test_scan_esde.py tests/test_scan_ppsspp.py` 1 failed, 209 passed;
  the one is `test_every_shipped_stored_scan_and_mapping_loads` (`esde`: `assert 4 == 5`), expected until
  Step 9.
- 2026-10-16 00:40 CDT: Steps 6–7: scanning.md edits 1–9 (rulings 2 and 3 applied) and writing.md edits
  1–3, each wrapped to the file's width (≤108 columns; table rows stay one line). Step 8:
  `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py` 4 passed.
- 2026-10-16 00:41 CDT: Step 9 (network). `uv run reap-scan apps accept retroarch`, exit 0:
  `retroarch: the stored scan can't be read, so it's replaced as if there were none: …/retroarch.scan.json:
  stored scan format 4, not 5; accept the app again` then `retroarch: accepted v1.22.2 (69a4f0e): 5541 keys
  in 17 places`. `uv run reap-scan apps accept esde`, exit 0: the same note for `esde.scan.json`, then
  `esde: accepted v3.5.0 (50e4b60): 204 keys in 6 places`. `uv run reap-scan apps accept ppsspp`, exit 0:
  the same note for `ppsspp.scan.json`, then `ppsspp: accepted v1.20.4 (fa50bb1): 885 keys in 7 places`.
  `--reviewed` scans, each exit 0: `retroarch v1.22.2: reproduces the stored scan`, `esde v3.5.0:
  reproduces the stored scan`, `ppsspp v1.20.4: reproduces the stored scan`. `git diff --stat
  src/reap/data/apps/`: `3 files changed, 3 insertions(+), 3 deletions(-)`, each file's `"format": 4,` →
  `"format": 5,` and nothing else (`git diff -U0`). No mapping's `reviewed` line changed.
- 2026-10-16 00:42 CDT: Step 10: `uv run pytest -q` 615 passed, 1 skipped; `uv run --isolated --python
  3.11 pytest -q` 615 passed, 1 skipped (611 + 4 new tests).
- 2026-10-16 00:43 CDT: self-review of the diff. None of the three stored scans uses `in_roms`, `needs` or
  `holds` (grep: 0 hits each), which is why each re-accept is a 1-line diff. `_place_diff`'s 12 fields and
  scanning.md's Changed list name the same 12. No other code reads place fields field by field (grep for
  `marker`, `WHENS`, `_place_diff` in `src/reap`). Three cosmetic points left as the brief and rulings wrote
  them (Open).

## Open / blocked

- Closed in `3e58841`: scanning.md item 4 is styled `**`holds`:**` as items 1–3 are, and the `first_run`
  bullet reads "`to` names that folder's base: … A `first_run` mover may carry `needs` as a `picker` may".
- Closed in `2cc90d9` (the final fix wave): the `holds` duplicate message names each doubled file once.
