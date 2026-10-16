# watermelonds-scanner task 1: the shared Android readers lifted out of melonDS's scanner

## Status: Done
Started: 2026-10-16 14:18 CDT · Updated: 2026-10-16 14:36 CDT
`reap.scan.apps.android` holds melonDS's readers, driven by a `Spec`; `melonds.py` is its constants, `SPEC`,
`newest`, `is_secret` and `scan`; melonDS's tree is in `tests/melonds_tree.py`. melonDS reproduces its stored
scan byte for byte offline and through the CLI; whole suite 664 passed, 1 skipped on 3.13 and 3.11. Committed
on `watermelonds-scanner` with this file (`e6a4aa0`); review round 1's two findings fixed.

## Goal

Task 1 of the watermelonds-scanner plan, run as a subagent on branch `watermelonds-scanner`: move
melonDS's Kotlin and Android-XML readers into `reap.scan.apps.android`, driven by a `Spec`, so Task 3 can
add WatermelonDS on the same readers; melonDS's tree moves to `tests/melonds_tree.py`. melonDS must
reproduce its stored scan byte for byte. Brief:
`.superpowers/sdd/2026-10-16-watermelonds-scanner/task-1-brief.md`, plus the controller's two rulings in
the dispatch (below).

## Decisions

- Controller's rulings on the brief: the test file's import list also takes `PREF_SYSTEM`
  (`test_an_app_fragment_is_followed` names it); Step 5 expects 51 passed (48 melonDS tests + 3 in
  `tests/test_architecture.py`), not 49.
- `android.py` and `melonds.py` are the brief's two code blocks, extracted by a script rather than retyped;
  the fixture block was moved by a script too (lines 7–930 of the old test file), so nothing in it was
  retyped.
- Besides the brief's checks, two extra ones on the real `2.0.1` clone, since the stored file doesn't
  cover everything the scan returns: `scan.where` (the report's file:line per item, not stored) dumped
  before and after the lift and compared, and the new `SPEC` compared field by field with the old
  module's constants and inline tokens. Both scripts are in the session scratchpad, not the repo.

## Progress

- 2026-10-16 14:19 CDT: Step 1: the fixture block (`PREFS` … `GITHUB_KEYS`) moved into
  `tests/melonds_tree.py` after the brief's head; the test file imports the brief's names plus
  `PREF_SYSTEM`. `cmp` of the moved block against the old file's lines 7–930, and of the remaining tests
  against its lines 931 on: both identical. Step 2: `uv run pytest -q tests/test_scan_melonds.py`
  48 passed.
- 2026-10-16 14:20 CDT: before touching the scanner, on the `2.0.1` clone: the brief's offline script
  printed `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`, and `scan.where` (70 entries) was
  saved as the baseline.
- 2026-10-16 14:20 CDT: Steps 3–4: `android.py` and `melonds.py` written from the brief. Step 5:
  `uv run pytest -q tests/test_scan_melonds.py tests/test_architecture.py` 51 passed.
- 2026-10-16 14:21 CDT: Step 6: architecture.md's `scan/apps/` row and Testing seams `app source` row, the
  brief's text; `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py` 4 passed.
- 2026-10-16 14:21 CDT: Step 7: `uv run python <scratch>/melonds_offline.py <clone> src/reap/data/apps/melonds.scan.json`
  printed `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`, exit 0. `scan.where` after the
  lift: `cmp` with the baseline, identical. Step 8: `uv run python -m reap.scan apps scan melonds --reviewed`
  printed `melonds 2.0.1: reproduces the stored scan`, exit 0.
- 2026-10-16 14:22 CDT: Step 9: `uv run pytest -q` 664 passed, 1 skipped; `uv run --isolated --python 3.11
  pytest -q` 664 passed, 1 skipped (Python 3.11.17).
- 2026-10-16 14:23 CDT: self-review. A diff of the old `melonds.py` (private names renamed to
  `android.py`'s) against `android.py` shows only the Spec parameters, the local renames that free the
  function names (`build_`, `stored`, `found`, `names`, `created`, `entries`), the split preferences-file
  reader, `row_classes`, and docstrings. `SPEC` against the old constants: 70 checks, all equal.
- 2026-10-16 14:36 CDT: review round 1 fixes (controller's rulings). architecture.md's `scan/apps/` row:
  "`find`, which `esde`, `ppsspp` and `melonds` use" became "… and `android` use", since `melonds.py` no
  longer imports `cpp` (`android.py` does; a grep of `src` finds `cpp` imported by `esde`, `ppsspp` and
  `android` only). `tests/test_scan_melonds.py`: `fragment` dropped from the import list; no remaining test
  calls it (it was only used inside `FILES`). An AST check confirms the other 11 imported names are each used.
  `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py tests/test_scan_melonds.py` 52 passed.

## Open / blocked

- `Spec.source` is not read by `android.scan` or any reader; melonDS's `newest` uses `SOURCE` directly.
  It is the brief's field, kept for Task 3.
- `Spec.row_classes` is not exercised by any test yet (melonDS's is empty); Task 2 adds its persist check.
- Two sentences describe the fork's tests before they exist: architecture.md's Testing seams row ("which a
  fork's tests overlay") and `tests/melonds_tree.py`'s docstring. Task 3 makes them true on this branch.
