# melonds-scanner task 2: melonDS's scanner on a made-up tree

## Status: Done
Started: 2026-10-16 00:50 CDT · Updated: 2026-10-16 02:14 CDT
`reap.scan.apps.melonds` written, registered, tested on a made-up tree (41 passed); review round 1's
three findings fixed; whole suite 656 passed, 1 skipped on 3.13 and 3.11; committed on `melonds-scanner`
with this file (`0077b3b`, fixes `70be093`). Its open items were closed by later commits (Open).

## Goal

Task 2 of the melonds-scanner plan, run as a subagent on branch `melonds-scanner`: write
`reap.scan.apps.melonds` (the brief's code), register it in `SCANNERS`, test it on a made-up tree in
`tests/test_scan_melonds.py`, and update `docs/architecture.md`'s `scan/apps/` row and Testing seams row.
Brief: `.superpowers/sdd/2026-10-15-melonds-scanner/task-2-brief.md`, plus the controller's four rulings
in the dispatch (pre-flight `.superpowers/sdd/2026-10-15-melonds-scanner/preflight.md`, I-2..I-5).

## Decisions

- Code, tests and doc text are the brief's, extracted verbatim by a script rather than retyped, with the
  controller's four rulings on top:
  - I-2: `_BIOS_FUNCTION` matches any `fun`, so a BIOS table function's body ends at the next function of
    any signature. The brief's pattern only matched `private fun x(configurationDir: DocumentFile)`, so
    `getDSiNandStatus`, the last table function, ran to the class's end and took in all four file names
    (the pre-flight saw 22 of 38 tests fail; the real source has the same order).
  - I-3: a loose `_CALL` pattern (`(?:\.get|\bput)…\(`, `\b` on `put` only, so `).getString(` is caught)
    and the `_argument` helper; a getter or setter call that neither strict pattern reads is a
    ScanError naming its first argument. The unresolved-constant message got the same wording ("which
    isn't a string literal or constant this scanner reads"). Without it `putString(userKey(), …)` was
    skipped without a word.
  - I-4 (test): the unreached-screen check asserts `label is None`, since the repository reads every
    firmware-screen key and the key stays as code-only.
  - I-5: `_build` collects every `:app:assemble<Variant>Release` and requires `gitHubProd` among them;
    the real `release.yaml` also assembles `playStoreProd` in a second job. The made-up `WORKFLOW` gained
    that job, and the variant test's regex lists both variants.
- No fixture was reflowed, so every line-number assertion is the brief's.
- Review round 1 (controller's ruling): code keys are read per call, not per line, and a Float call is a
  scanner problem with its own message. A getter is seen only with a receiver (`.getString(`), as the
  brief's patterns had it. A receiver-less one, as inside `with(preferences) { … }`, isn't. A grep of the
  five code files in the `2.0.1` clone finds none.

## Progress

- 2026-10-16 00:51 CDT: Step 1: `tests/test_scan_melonds.py` extracted verbatim from the brief's first
  python block by a script (scratchpad `scripts/extract_task2.py`), then the two test rulings: I-4 (the
  unreached-screen assertion checks `label is None`) and I-5 (`WORKFLOW` gains the Play Store job after
  `artifacts:`; the variant test's first regex lists `gitHubNightly, playStoreProd`). Step 2 RED:
  `uv run pytest -q tests/test_scan_melonds.py` stopped at collection, `ImportError: cannot import name
  'melonds' from 'reap.scan.apps'`, 1 error.
- 2026-10-16 00:52 CDT: Step 3: `src/reap/scan/apps/melonds.py` copied from the brief's second python
  block, then I-2, I-3 and I-5; `SCANNERS` gains `melonds`. Step 4: `uv run pytest -q
  tests/test_scan_melonds.py` 38 passed. Step 5: architecture.md's `scan/apps/` row and Testing seams
  `app source` row, the brief's text.
- 2026-10-16 00:53 CDT: Step 6: `uv run pytest -q` 653 passed, 1 skipped; `uv run --isolated --python
  3.11 pytest -q` 653 passed, 1 skipped (Python 3.11.17). 615 after Task 1 + 38.
- 2026-10-16 00:54 CDT: self-review. `diff` of the scanner against the brief's block shows exactly the
  four rulings' lines (`_CALL`, `_BIOS_FUNCTION`, `_argument`, the guard, the reworded message, the
  `variants` list); `diff` of the test file shows exactly I-4's line, I-5's nine `WORKFLOW` lines and its
  regex. Two doc points left for the controller (Open). Committed as `0077b3b`.
- 2026-10-16 01:08 CDT: review round 1 fixes. Important: the I-3 guard checked the line, not each call,
  so a second getter on a line was dropped (literal key) or let through (expression key), and a Float
  call was dropped. `_code_keys` now reads each `_CALL.finditer` match on its own, `_GETTER` or
  `_SETTER` anchored at the call (`pattern.match(line, call.start())`), and raises when neither reads
  it; `_CALL` takes `Float`, and a Float call raises `<getFloat|putFloat> names <arg>, a Float key, which
  this scanner doesn't type`. The default read needed no change: `_LITERAL` only accepts a literal closed
  by the call's own `)`, so a later call never becomes a default (now said in `_literal`'s docstring).
  Minors: the `usernameKey` assertion for the strict-match unresolved branch; architecture.md's `cpp`
  cell reworded to name who uses `find` and the C++ readers. Tests added first: 3 failed, 38 passed
  (StopIteration for `old_sorting_mode`; DID NOT RAISE twice); after the fix `uv run pytest -q
  tests/test_scan_melonds.py tests/test_architecture.py tests/test_docs_terms.py` 45 passed; whole suite
  656 passed, 1 skipped on 3.13 and 3.11. The fixed scanner on the local `2.0.1` clone: 60 keys, 7
  places, stored scan byte-identical to the pre-flight's.

## Open / blocked

- Closed in `70be093`: architecture.md's `scan/apps/` row names who uses `cpp`'s helpers (`find` for
  `esde`, `ppsspp` and `melonds`; the C++ readers for `esde` and `ppsspp`).
- Closed in `3e58841`: scanning.md's Release rules table names melonDS's rule, the highest `N.N.N` tag
  (design decision 9).
- Closed in `3e58841`: Task 3 ran the scanner on the real `2.0.1` source and stored the result.
