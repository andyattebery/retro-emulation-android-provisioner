# watermelonds-scanner task 2: the shared readers learn a fork's shapes; the pack's pick as a release rule

## Status: Done
Started: 2026-10-16 14:39 CDT · Updated: 2026-10-16 14:53 CDT
The readers read the fork's shapes and `pack_release` exists; melonDS reproduces byte for byte offline and
through the CLI; whole suite 685 passed, 1 skipped on 3.13 and 3.11. One deviation from the brief, `_FUN`
made linear, awaits the controller's ruling. Committed on `watermelonds-scanner` with this file.

## Goal

Task 2 of the watermelonds-scanner plan, run as a subagent on branch `watermelonds-scanner`: extend
`reap.scan.apps.android`'s readers for the source shapes WatermelonDS has (each extension quiet on melonDS),
and add `pack_release` to `reap.scan.release`. melonDS must still reproduce its stored scan byte for byte.
Brief: `.superpowers/sdd/2026-10-16-watermelonds-scanner/task-2-brief.md`; corrections in
`task-2-rulings.md` (six rulings) override it where they differ.

## Decisions

- Rulings applied as written: (1) the constant-named-file test's second assertion expects `:7`, since its
  `.replace` deletes the `PREFERENCES_NAME` line; (2) `_PREFS_NAME`'s identifier branch is SCREAMING_CASE
  only (`[A-Z_][A-Z0-9_]*`): the brief's `[A-Za-z_]\w*` matches melonDS's test substitution
  `name, Context.MODE_PRIVATE` and raises the constant message instead of `no getSharedPreferences`
  (checked: wide regex matches that line, narrow doesn't, narrow matches `PREFERENCES_NAME`); (3) the release
  tests' appended block imports `json` and `pytest` itself; (4) the plain-Preference-with-a-default guard also
  covers a listed row class, with one more assertion in the listed-row test; (5) the docs' git-only sentence in
  the old sentence's form; (6) counts 16 + 48 and 685.
- The brief's code blocks went into `android.py` by `sed` line ranges from the brief (spliced, not retyped);
  the test file likewise (brief lines 39–451), then rulings 1 and 4 edited in.
- **Deviation from the brief, not covered by a ruling:** `_FUN` is
  `^\s*(?:[\w<>,]+\s+)*fun\s+…` rather than the brief's `^\s*(?:[\w<>, ]+\s)*fun\s+…`. The brief's modifier
  class holds a space and `\s` matches one too, so a line that isn't a function backtracks through every
  way of splitting its leading spaces: exponential in them. On the real 2.0.1 clone that was 4.0 s of a
  4.1 s offline scan, nearly all of it on four lines of `AndroidRetroAchievementsRepository.kt` (122–124,
  32-space indent, about 1 s each; 121, 28 spaces, 0.2 s); each further space multiplies it by about
  1.65, so a fork's deeper line could stall the scan. The rewrite keeps spaces out of a modifier, so the
  modifier and separator classes are disjoint and no split is retried. Equivalence
  on the case set (every line of all 606 `.kt` files in the 2.0.1 clone, 39,952 lines): on the 38,585 lines
  the old pattern can finish (≤ 24 spaces in the `[\w<>,\s]` prefix) both give the same match and groups
  (1,982 functions); the 1,367 others have no `fun` in that prefix, so neither pattern matches them. The
  offline scan then takes 0.06 s. Script: session scratchpad `task2/fun_equivalence.py`.
- `Spec.named_files`'s comment now says the name may be a `const val`, since `named_preferences_file`
  reads one.
- An extra check beyond the brief's: melonDS's `scan.where` (the report's file:line per item, not stored)
  dumped with Task 1's script and compared with Task 1's `where-after.json`: identical, before and after the
  `_FUN` change.

## Progress

- ~2026-10-16 14:41 CDT: Step 1: `tests/test_scan_android.py` from the brief, rulings 1 and 4 applied. Step 2:
  collection error, `CodeFile.__init__() got an unexpected keyword argument 'receivers'`. With only `CodeFile`'s
  two fields added: 15 failed, 1 passed, each on its own shape; the one pass is
  `test_calls_outside_a_skipped_function_are_still_read`, which the old reader already satisfies (it reads
  every line, so it raises at `SettingsBackupManager.kt:16`).
- 2026-10-16 14:43 CDT: Step 3 done (patterns, `kind`, `screen_keys` with ruling 4's guard, `code_keys` and its
  helpers, `named_preferences_file`). Step 4: `uv run pytest -q tests/test_scan_android.py
  tests/test_scan_melonds.py` 64 passed (16 + 48).
- ~2026-10-16 14:45 CDT: Step 5: the release tests appended (ruling 3's imports). Step 6: collection
  ImportError, `cannot import name 'pack_release' from 'reap.scan.release'`. Step 7: `pack_release` and
  `_repository` from the brief; `NetError`, `ResolveError`, `CacheError` all extend `ReapError`
  (`src/reap/errors.py`). Step 8: `uv run pytest -q tests/test_scan_release.py tests/test_architecture.py`
  10 passed.
- ~2026-10-16 14:46 CDT: Step 9: offline script printed `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`;
  `uv run python -m reap.scan apps scan melonds --reviewed` printed `melonds 2.0.1: reproduces the stored scan`.
  `scan.where` identical to Task 1's.
- ~2026-10-16 14:47 CDT: Step 10: scanning.md's first Release rules row (the brief's text, checked by `grep -xF`
  against the brief's line) and the git-only sentence (ruling 5, wrapped at 103 characters); architecture.md's
  `scan/gitcache.py`, `scan/release.py` cell. `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
  4 passed.
- ~2026-10-16 14:48 CDT: Step 11 first run: 685 passed, 1 skipped on 3.13.16 and on 3.11.17.
- ~2026-10-16 14:50 CDT: self-review found `_FUN`'s exponential backtracking (Decisions); rewritten and
  checked for equivalence on the clone. Step 9 again: offline `60 keys in 7 places; byte-identical (13664 vs
  13664 bytes)` in 0.06 s (was 4.1 s), `scan.where` identical, `--reviewed` `melonds 2.0.1: reproduces the
  stored scan`.
- 2026-10-16 14:52 CDT: Step 11 on the final tree: `uv run pytest -q` 685 passed, 1 skipped;
  `uv run --isolated --python 3.11 pytest -q` 685 passed, 1 skipped.

## Open / blocked

- The `_FUN` rewrite is a deviation the controller hasn't ruled on (Decisions). No test pins its speed;
  one could (a deeply indented non-function line), at the cost of the 685 count.
- A setter in a `receivers` CodeFile is routed by the nearest `.edit` before it, searched back through the
  whole file, not just its own function: a write through an `editor` parameter, with no `.edit` of its own,
  would take an earlier function's receiver without a ScanError. That is the brief's rule; Task 3's
  WatermelonDS files are where it would show.
