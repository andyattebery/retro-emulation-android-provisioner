# melonds-scanner task 2: melonDS's scanner on a made-up tree

## Status: Done
Started: 2026-10-16 00:50 CDT · Updated: 2026-10-16 00:54 CDT
`reap.scan.apps.melonds` written (the brief's code plus rulings I-2, I-3, I-5), registered, tested on a
made-up tree (38 passed); whole suite 653 passed, 1 skipped on 3.13 and 3.11; committed on
`melonds-scanner` with this file. Awaiting the controller's review. Not yet run on the real source (Task 3).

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
  regex. Two doc points left for the controller (Open).

## Open / blocked

- architecture.md's new `scan/apps/` row (the brief's text) says `cpp` holds helpers "the C++ scanners
  share", but `melonds`, a Kotlin scanner, imports `find` from it too.
- scanning.md's Release rules table files a GitHub-release app under "the release the pack resolver
  picks"; melonDS's rule is the highest `N.N.N` tag (design decision 9). Outside Task 2's files.
- Task 3 runs the scanner on the real `2.0.1` source and stores the result.
