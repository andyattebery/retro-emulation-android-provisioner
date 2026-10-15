# ppsspp-scanner task 2: PPSSPP's scanner, the C++ helpers shared

## Status: Done
Started: 2026-10-15 13:36 CDT · Updated: 2026-10-15 13:41 CDT
Helpers moved to `cpp.py`, PPSSPP's scanner built test-first on a made-up tree (39 tests), the normal
flavor read inside `productFlavors`; whole suite 586 passed, 2 skipped on 3.13 and 3.11; committed on
`ppsspp-scanner` with this file.

## Goal

Task 2 of the ppsspp-scanner plan (`plans/2026-10-15-ppsspp-scanner.md`, Task 2), run as a subagent on
branch `ppsspp-scanner`: move the C++-reading helpers out of ES-DE's scanner into
`src/reap/scan/apps/cpp.py`, add `src/reap/scan/apps/ppsspp.py` and register it in `SCANNERS`, test it on
a made-up tree in `tests/test_scan_ppsspp.py`, and keep `docs/architecture.md` true for the new modules.
Task 3 runs the scanner on the real source.

## Decisions

- Code and tests are the plan's blocks, applied verbatim, with the controller's rulings on top.
- **The normal flavor is read inside `productFlavors` (ruling I-3).** At v1.20.4 the real
  `android/build.gradle.kts` has a `create("normal") {` in `sourceSets` first, holding only
  `res.directories.add("normal/res")`, so the plan's `_build` would raise "the normal flavor has no
  applicationId" on the real file. `_gradle_block` takes an `after` index, and `_build` finds
  `productFlavors {` first, then the flavor inside it. The made-up `GRADLE_KTS` gained a `sourceSets`
  block of the real file's shape, which moves `where["build"]` to `build.gradle.kts:16` (the
  `applicationId` inside `productFlavors`, counted on the tree). With the plan's lookup the tree's first
  `create("normal") {` is line 10, the `sourceSets` one.
- **One helper message changed (ruling M-3).** `compiled_lines` reports an unterminated `#if` as
  "{file}: a #if never ends"; ES-DE's helper named `setDefaults`. No test matches either text. Every other
  helper line is the old one, renamed (`_find` → `find`, `_method` → `method`, `_strip_comment` →
  `strip_comment`, `_android_lines` → `compiled_lines` with the condition and file passed in).
- ES-DE's `_condition` stays in `esde.py` under its "reading the source" header: it decides which macros
  ES-DE's build defines, which is per app.
- The `_gradle_block` docstring is wrapped after "to" rather than "to its", to keep it within the file's
  ~112-column docstring width; the text is the ruling's.
- architecture.md's Testing seams cell is written with balanced backticks (ruling M-1).

## Progress

- 2026-10-15 13:36 CDT: baseline `uv run pytest -q tests/test_scan_esde.py` 33 passed;
  `tests/test_architecture.py` 3 passed.
- 2026-10-15 13:37 CDT: Step 1. `cpp.py` written; `esde.py` imports `compiled_lines, find, method,
  strip_comment`, its four helpers and `_DIRECTIVE` deleted. `uv run pytest -q tests/test_scan_esde.py
  tests/test_architecture.py` 36 passed (33 + 3).
- 2026-10-15 13:37 CDT: Steps 2–3. `tests/test_scan_ppsspp.py` written (39 tests) with I-3's `sourceSets`
  block and `:16`. RED: `uv run pytest -q tests/test_scan_ppsspp.py` stopped at collection,
  `ImportError: cannot import name 'ppsspp' from 'reap.scan.apps'`.
- 2026-10-15 13:38 CDT: Step 4. `ppsspp.py` written, I-3's `_gradle_block`/`_build` change applied,
  `ppsspp` registered. Step 5 GREEN: `uv run pytest -q tests/test_scan_ppsspp.py` 39 passed. On the tree,
  the plan's lookup (`_gradle_block(gradle, 'create("normal") {')`) lands on lines 10–12 (`sourceSets`);
  the new `_build` gives `org.ppsspp.ppsspp`, `normal`, 36 at `build.gradle.kts:16`.
- 2026-10-15 13:38 CDT: Step 6, architecture.md's `scan/apps/` Modules row and the app-source Testing
  seams row.
- 2026-10-15 13:40 CDT: Step 7. `uv run pytest -q` 586 passed, 2 skipped; `uv run --isolated --python
  3.11 pytest -q` 586 passed, 2 skipped (547 + 39). No warnings.
- 2026-10-15 13:41 CDT: self-review of the diff. The old helper bodies, diffed against `cpp.py`, differ
  only by the `condition`/`file` parameters and the M-3 message. No unused imports in the four changed
  Python files. Every Review Focus test (1–5) is present and asserts the scanner problem or value it
  names.

## Open / blocked

- Nothing open for Task 2. Task 3 runs the scanner on PPSSPP's real v1.20.4 source.
