# impl-09 Task 5: core facts (`reap-scan cores`, `data/cores/<core>.scan.json`)

## Status: Done
Started: 2026-11-09 00:33 CST · Updated: 2026-11-09 00:45 CST
The reader, the 24 Specs, the stored-core file, `Apps.core`, `GitCache.branch` and `reap-scan cores scan|accept` are
built and tested offline; 1184 passed, 1 skipped on 3.13 and 3.11. Committed on `impl-09-scoped-files`. The 24 real
scans are Task 6's; the docs are Task 8's.

## Goal
Each RetroArch core's `library_name`, read from `retro_get_system_info` at the head of the branch the buildbot builds,
by one reader driven by a per-core `Spec`; stored by `reap-scan cores accept` as `data/cores/<core>.scan.json` and
read through `Apps.core(core)`. Offline: made-up trees and a fake cache; Task 6 runs the 24 real scans. Brief:
`.superpowers/sdd/impl-09-scoped-files/task-5-brief.md`.

## Decisions
- **Case set:** `defaults.yaml` holds 24 cores, exactly the brief's table (checked with `uv run python` over the
  file); `SPECS`' keys are tested equal to them. Right-hand-side shapes in the table: 16 literal, 4 same-file define
  (the mednafen four), 2 macro on an identifier (fbneo, mgba), 1 macro on a call (stella), 1 literal + build define
  (vice_x64sc). Each shape has a reader test.
- **The report reuses `compare.Report` through two hooks** (`_against`, `_nothing_stored`), which `CoreReport`
  overrides, instead of a second render loop. `against` holds the stored commit; the header shows `[:7]`.
- **The search starts on the `retro_get_system_info` line itself**, not the line after (the brief says "later"): a
  one-line function would otherwise be missed, and the function line can't match unless it assigns the name.
- **Each line is read without its `//` comment** (`cpp.strip_comment`), so a commented-out old assignment above the
  real one isn't taken. Not in the brief; one call.
- **A literal holding a backslash isn't a token**, so it's "can't read" rather than stored with its escape unread.
  An empty name is a ScanError in the reader (`StoredCore` refuses it too).
- **`where` is the assignment's line** in `spec.file`, also for a macro-read name: the brief's one example; the macro
  error names the macro file.
- **Accept doesn't load the stored file:** nothing a mapping uses can break on a core, so there is nothing to compare
  before writing, and a hand-edited file is replaced (scan refuses it with "accept the core again", as for apps).
- **`_check_options` refuses without consulting `apps.core`**: the facts' `options` is always None, so a branch on
  it would be dead. Its now-unused `core` and `apps` parameters are dropped.
- **`CoreSource` checks its three fields are non-empty text**, as `Folders` checks `layout`.

## Progress
- 2026-11-09 00:39 CST RED: the five test files fail (4 collection ImportErrors on `load_core`, `CoreSource`, …;
  `GitCache` has no `branch`).
- 2026-11-09 00:43 CST GREEN: 242 passed in the five files; full suite 1184 passed, 1 skipped on 3.13 and 3.11
  (1156 before: 28 new tests).
- 2026-11-09 00:45 CST committed.

## Open / blocked
- `appdata.py` is 1793 lines (the backlog already proposes splitting it); not split here, per the brief.
- Docs for `reap-scan cores`, `data/cores/`, the `Spec` and the new `_check_options` text are Task 8's.
