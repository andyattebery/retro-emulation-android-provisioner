# watermelonds-scanner task 2: the shared readers learn a fork's shapes; the pack's pick as a release rule

## Status: Done
Started: 2026-10-16 14:39 CDT · Updated: 2026-10-16 15:50 CDT
The readers read the fork's shapes and `pack_release` exists; melonDS reproduces byte for byte offline and
through the CLI. Feature commit `7d734f4`; review fixes `8858c73` (round 1), `77fcca5` (round 2), and round 3's
in a fourth commit on `watermelonds-scanner`. Whole suite 690 passed, 1 skipped on 3.13 and 3.11. The `_FUN`
rewrite was accepted.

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
- **Deviation from the brief, accepted in review round 1 (the reviewer confirmed it by probe):** `_FUN` is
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
- ~2026-10-16 14:55 CDT: committed `7d734f4`.
- 2026-10-16 15:12 CDT: review round 1. The controller accepts the `_FUN` change. Seven findings to fix:
  `_body_end` counts braces inside strings (a skip can run to the end of the file); `_route` looks back past
  its own function; `pack_release`'s fallback and prerelease behaviour to be pinned by tests; a listed row's
  guard to catch any `persist…(` call; a test pinning `_FUN`'s speed; the release tests' imports moved to the
  top; `_PARENT`'s `re.DOTALL` dropped.
- 2026-10-16 15:18 CDT: round 1 fixed, tests first. Before the code changes, the new assertions failed for the
  stated reasons: the `persistLong` row (DID NOT RAISE), the `writeEnabled` setter (DID NOT RAISE: it took
  `skip`'s `statePreferences`), and the `startsWith("{")` skip (`no function createCheatsJson to skip`, since the
  skip ran to the end of the file). The never-closing variant, run by hand on the old code, returned only the
  mirror key and no error. The three pins (newer prerelease, fallback to `0.7.0`, `_FUN` on 64 spaces) already
  passed: they pin behaviour that is right as written.
  - Changes: `_body_end` ends a brace body at the signature's indent plus `}`, else raises
    `<name>'s body never closes`; `_route`'s look back stops at `_FUN_START` (`fun <name>(`, so a multi-line
    signature stops it too); the listed-row guard uses `_ANY_PERSIST`; `re.DOTALL` is gone; the release tests'
    imports are at the top.
  - `_body_end` now runs only for a function whose body is used (a skip, or one taking `key: String`). Every
    other function's body is read line by line anyway, so a body that doesn't close at its indent is no
    problem there. Case set, melonDS's 5 code files: 115 functions, all brace bodies, 1 with a key parameter
    (`onSharedPreferenceChanged(…, key: String?)`, whose body makes no getter or setter call); all 115 close
    at their indent, so the rule would be quiet on melonDS even if it ran for every function.
  - `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_release.py` 74 passed
    (18 + 48 + 8). The offline script printed `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`.
    `scan.where` is identical to Task 1's. `--reviewed` printed `melonds 2.0.1: reproduces the stored scan`.
    `uv run pytest -q` 688 passed, 1 skipped; on 3.11, 688 passed, 1 skipped.
- ~2026-10-16 15:18 CDT: committed `8858c73` (time from the commit date).
- 2026-10-16 15:32 CDT: review round 2, three items.
  - Round 1's exact `<indent>}` match passed over a close carrying a comment or trailing whitespace
    (`    } // end restore`), so the skip ran into the next function's `}` and dropped its key silently.
  - The task file's Open line overstated the rule.
  - `_FUN_START` missed `fun <T> List<T>.ext(` and `fun <T : Enum<T>> f(`, and didn't stop at `init {` or
    constructors.
- 2026-10-16 15:34 CDT: round 2 fixed, tests first. Before the code change, the trailing-comment close
  dropped `settings_last_restore`, and the generic-extension setter didn't raise (it took `skip`'s
  `statePreferences`). The unbraced variant (restoreSettingsJson's `}` removed), run by hand on round 1's code,
  returned only the mirror key and no error.
  - Changes: `_body_end` ends a brace body at the first later non-blank line indented no deeper than its
    signature. That line must begin with `}` (anything may follow); a line that doesn't, or no such line,
    raises `<name>'s body never closes`.
  - `_FUN_START` is now its modifiers (annotations too) followed by `fun\b`, or `init\s*\{`, or `constructor\(`.
  - Checks: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py` 66 passed. The offline
    script printed `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`; `scan.where` is identical;
    `--reviewed` reproduces. The case set again shows 115 functions, 0 whose body never closes. `uv run
    pytest -q` 688 passed, 1 skipped; 3.11 the same.
- ~2026-10-16 15:35 CDT: committed `77fcca5` (time from the commit date).
- 2026-10-16 15:47 CDT: review round 3, three items.
  - `_body_end` measured indentation in characters, so a tab-indented signature over a space-indented body
    skipped to the class's `}` and dropped later keys silently.
  - A `} catch (…) {` at the signature's indent closed the body, so a literal key in a skipped function's
    catch block was read.
  - Anchoring `_FUN_START` lost `@Deprecated("Use foo()") fun …`.
- 2026-10-16 15:48 CDT: round 3 fixed, tests first. Before the code change: the tab case didn't raise; the
  try/catch case read `settings_restore_error`; the `@Deprecated("Use foo()")` setter didn't raise
  (`@Deprecated("x")` already stopped).
  - Changes: `_body_end` raises `the indentation around <name> mixes tabs and spaces` unless a line's
    leading whitespace and the signature's are one a prefix of the other. A dedented `}` line that opens a
    brace again continues the body. `_FUN_START` has the old `fun <name>(` form back as a further
    alternative.
  - `RESTORE_KT`, `RESTORE_KEYS` and `SKIP_BOTH` were lifted out of the skip test so that the two new tests
    share them.
  - Checks: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py` 68 passed. Offline
    `60 keys in 7 places; byte-identical (13664 vs 13664 bytes)`; `scan.where` identical; `--reviewed`
    reproduces. Case set: 115 functions, 0 failing. `uv run pytest -q` 690 passed, 1 skipped; 3.11 the same.

## Open / blocked

- Nothing from this task is blocked. For Task 3, on WatermelonDS's real files:
  - A skipped or helper function's body ends at the first later non-blank line indented no deeper than its
    signature that begins with `}` and opens no brace again. A `} else {`, `} catch (…) {` or `}.also {` line
    continues the body. The scan stops with a ScanError instead of skipping on into the next function in
    three cases: the dedented line isn't a `}`; the body never dedents; or a line's indentation and the
    signature's mix tabs and spaces (neither leading whitespace a prefix of the other), so their depths can't
    be compared.
  - `_route`'s look back still doesn't stop at property accessors (`get()`/`set(value)`). The round-2 ruling
    listed `fun`, `init {` and `constructor(` only, and a bare `get(`/`set(` can't be told from a call
    without more context. A setter in an accessor with no `.edit` of its own could still take an earlier
    `.edit`'s file.
