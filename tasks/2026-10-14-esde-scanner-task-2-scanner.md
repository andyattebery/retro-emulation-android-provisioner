# esde-scanner task 2: ES-DE's scanner

## Status: Done
Started: 2026-10-14 23:37 CDT · Updated: ~2026-10-15 08:13 CDT
ES-DE's scanner built test-first with both corrections and the task review's two fixes, 32 passed; whole
suite 531 passed, 2 skipped on 3.13 and 3.11; committed on `esde-scanner`.

## Goal

Task 2 of the esde-scanner plan, run as a subagent on branch `esde-scanner`: write
`src/reap/scan/apps/esde.py` (ES-DE's scanner against format 2), register it in `SCANNERS`, test it on a
made-up source tree in `tests/test_scan_esde.py`, and add it to `docs/architecture.md`. Brief:
the Task 2 section of `plans/2026-10-14-esde-scanner.md`, plus the controller's two corrections in the
dispatch (unlabelled non-placeholder commands; the never-saved check in `saveMap` too).

## Decisions

- Test file and scanner are the brief's two code blocks, extracted from the brief by script (not retyped),
  with the controller's two corrections on top. Everything else as the brief has it.
- Correction 1: in `_systems`, an unlabelled command is skipped only when its text (stripped) starts with
  `PLACEHOLDER`; any other raises `es_systems.xml: <system> has an unlabelled command that isn't a
  PLACEHOLDER`. Test `test_an_unlabelled_command_that_isnt_a_placeholder_is_a_scanner_problem` unlabels n64's
  `Native port`. The docstring says so.
- Correction 2: `_settings_file` also finds `void saveMap(` and requires `settingsSkipSaving.cbegin()` before
  the first later line that is `}` at the signature's indentation (the preflight read the real closing brace
  as `    }`). Inline there, so the brief's `_method` (exact signature, lone `}` at column 0) stays untouched.
  The made-up `saveMap` got a loop body with the skip check and the node writes, as ES-DE's has.
- The saveMap check first went without a test of its own (the counts given, 29 and 528, left no room). The
  controller then ruled the count was the cause and asked for one: added as a second commit.
- Task review, two fixes the controller ruled in (a scanner problem is never a silent change):
  - A find rule with no `androidpackage` entry is a scanner problem when a command names it, not commands
    stored with `packages=()`.
  - The ROMs folder's default location is checked against ANDROID.md: `"located in the root of you device's
    internal storage"` joins `_ROMS_PHRASES`. It keeps the doc's "you" typo, so fixing the typo also forces
    a re-read.
  Both were checked read-only against a v3.5.0 clone (the controller's scratch copy) before the guards
  went in, so neither fires on the real source.

## Progress

- 2026-10-14 23:38 CDT: Step 1 tests written (brief's block + correction 2's `saveMap` body + correction 1's
  test, 29 tests). Step 2 RED: `uv run pytest -q tests/test_scan_esde.py`: `ImportError: cannot import name
  'esde' from 'reap.scan.apps'`, 1 error during collection.
- 2026-10-14 23:39 CDT: Step 3, brief's scanner verbatim + registry: 28 passed, 1 failed (correction 1's
  test, DID NOT RAISE). Both corrections applied: 29 passed (Step 4).
- 2026-10-14 23:39 CDT: probe: saveMap without its skip check gives `Settings.cpp: saveMap no longer has
  'settingsSkipSaving.cbegin()'`; saveFile without it gives the saveFile error; no saveMap gives `the
  settings writer no longer has 'void saveMap('`. The changed-writer test's edit replaces both
  `append_attribute("value")` in the fixture, and saveFile's body no longer holds it: a real absence.
- 2026-10-14 23:40 CDT: Step 5, architecture.md's `scan/apps/` row and `app source` seam row.
- 2026-10-14 23:41 CDT: Step 6: `uv run pytest -q` 528 passed, 2 skipped; `uv run --isolated --python 3.11
  pytest -q` 528 passed, 2 skipped (499 + 29). Diff against the brief's two blocks: only the two corrections.
  Committed as 107e5b2.
- 2026-10-14 23:43 CDT: `test_a_save_map_without_the_skip_check_is_a_scanner_problem` added: removes the
  skip block at saveMap's indentation (it occurs once; saveFile's `settingsSkipSaving.cbegin()` stays) and
  expects `saveMap no longer has 'settingsSkipSaving.cbegin()'`. The scanner without its saveMap lines
  raises nothing on that tree, so the test needs the guard. 30 passed; `uv run pytest -q` 529 passed,
  2 skipped; `uv run --isolated --python 3.11 pytest -q` 529 passed, 2 skipped. Committed as 013b054.
- 2026-10-14 23:52 CDT: Review fixes. Clone checked first: HEAD 50e4b60 is the peeled commit of
  `refs/tags/v3.5.0` (`.git/HEAD`, `packed-refs`). A `python3 -I` scratch script over its es_systems.xml,
  es_find_rules.xml and ANDROID.md found: 105 rules, all of type `androidpackage`; 747 commands naming
  104 emulators, none without a rule and none whose rule is empty (fewest packages: 1). The ROMs phrase
  appears once, ANDROID.md:19. Tests `test_a_find_rule_without_an_android_package_is_a_scanner_problem`
  and `test_a_reworded_roms_location_is_a_scanner_problem` added. RED: 2 failed (DID NOT RAISE), 30
  passed. Fixed: 32 passed. `uv run pytest -q` 531 passed, 2 skipped; `uv run --isolated --python 3.11
  pytest -q` 531 passed, 2 skipped.
- ~2026-10-15 08:13 CDT (reconstructed): the Goal's brief citation corrected to the plan's Task 2 section, in
  `3a4ed2e`.

## Open / blocked

- saveMap's end is the first later line that is `}` at the signature's indentation. If a reformat moved that
  brace, the search would run on into saveFile's string loop (whose `    }` matches) and pass on saveFile's
  token: the probe shows it. Same kind of rule as `_method`'s lone `}`; left as is.
- The real ES-DE source wasn't read here (no network in this task); the preflight's reading of v3.5.0
  (12 unlabelled commands, all `PLACEHOLDER %ROM%`; saveMap's closing `    }`) is what the two corrections
  rest on. Task 3's real scan is where they meet the real files.
