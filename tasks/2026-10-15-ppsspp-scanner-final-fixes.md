# ppsspp-scanner final fixes: the whole-branch review's fix wave

## Status: Done
Started: 2026-10-15 14:46 CDT · Updated: 2026-10-15 14:54 CDT
All ten items in one commit with this file; PPSSPP's `--reviewed` scan reproduces; suite 593 passed, 2
skipped on 3.13 and 3.11.

## Goal

One fix wave on branch `ppsspp-scanner`, from the final whole-branch review: scanning.md and writing.md
statements the branch left false or missing, token checks for the two source facts PPSSPP's stored defaults
rest on, ppsspp.py's docstring, the task-3 file's touch-`Scale` record, and a "Run outcome" section in the
plan. One commit. Report: `.superpowers/sdd/2026-10-15-ppsspp-scanner/final-fix-report.md`.

## Decisions

- **All three touch lines are pinned, not only Scale's.** The brief names the `ini3_`/`scale` form; the
  stored X and Y defaults (120 keys with Scale) rest on the same `!section ||` rule at `:117` and `:120`,
  so the scanner pins the form for x, y and scale. Same token shape, two more `find`s.
- **`applyDefaultPerSetting = false;` must be on the line after the `ResetToDefault` test,** not anywhere in
  `Config.cpp`: the fact is that the reset turns the per-setting defaults off, so the token is checked where
  it does that (`:1297` after `:1296`), as the folder picker's intent is checked beside `"browse_folder"`.
- **The Config.h check runs on every line,** after the `//` comment is stripped, so a comment naming
  `CanResetToDefault` doesn't trip it and a reformatted declaration does, inside a struct or not.
- **settings.md's raw-key rules are left as they are.** "An unknown key is an error" is what happens to a
  key in a free-keyed section. "Every key that app has" is the docs' wording for the stored scan's keys
  (also scanning.md:10, spec.md:217); the final review raised it as Minor 1, and the ruling was the
  case-list line, not a rewording.
- **The ES-DE `keeps_foreign` example stays, marked "(not yet read by its scanner)".** The design doc (row
  2) and writing.md:103 both say ES-DE drops lines it doesn't write; the stored scan doesn't state it.

## Progress

- 2026-10-15 14:46 CDT: read the brief, the final review, the run ledger, `docs/spec.md` (Terms, feature
  13), `docs/architecture.md`, `docs/topics/scanning.md`, the plan's Global Constraints, `ppsspp.py`,
  `cpp.py` and `tests/test_scan_ppsspp.py`.
- 2026-10-15 14:46 CDT: the token text, read from the bare cache at `fa50bb1` (read-only):
  `Core/Config.cpp:1296` `if (configBlock->ResetToDefault(meta.section)) {`, `:1297`
  `applyDefaultPerSetting = false;` (`:1767`'s `if (!configBlock->ResetToDefault(…` is not a substring
  match); `Core/ConfigSettings.cpp:117`, `:120`, `:123` the touch position's `!section || (…` lines for x,
  y and scale; `Core/Config.h` has 3 `CanResetToDefault` lines (`:97`, `:144`, `:162`), each exactly the
  scanner's `_RESETS`.
- ~2026-10-15 14:48 CDT: docs. scanning.md: the `per_game` bullet's rule for a file with no `per_game` key
  (checked on the stored scans: RetroArch's `game_override` takes `retroarch.cfg`, 0 of 4718 keys
  `per_game`, and `game_remap` takes `core_remap`, 0 of 823; PPSSPP's `game_config` 589 of 817 and
  `game_controls` 68 of 68); PPSSPP's free-keyed sections (none of the three among the stored scan's 24
  sections); PPSSPP's release rule; "(not yet read by its scanner)" after ES-DE's `keeps_foreign` example.
  writing.md: the binding encoding is a link to scanning.md's row. `tests/test_docs_terms.py` 1 passed.
- ~2026-10-15 14:49 CDT: scanner RED. The `CONFIG_CPP` stub gained `ReadAllSettings`' reset rule (after the
  tables, so the tests' line numbers hold) and `SETTINGS_CPP` the touch position's reader; three tests.
  `uv run pytest -q tests/test_scan_ppsspp.py`: 3 failed (each `DID NOT RAISE ScanError`), 43 passed.
- 2026-10-15 14:50 CDT: scanner GREEN. `_default_rules` pins the reset rule and the three touch lines;
  `_structs` refuses a `CanResetToDefault` line that isn't exactly `_RESETS`; the docstring names
  `InputDeviceState.java`. Covering tests 47 passed. `uv run python -m reap.scan apps scan ppsspp
  --reviewed`: `ppsspp v1.20.4: reproduces the stored scan`, exit 0, first try.
- 2026-10-15 14:51 CDT: records. The task-3 file: Decisions hold the controller's touch-`Scale` ruling and
  its reason, Open is the user's decision with the "neither the reset value nor what lands in the file"
  claim corrected, the keys are the 30 touch-position scales per orientation (the stored scan has 30 at
  `1.150000` and 2 stick-head scales at `1.000000` in each of `TouchControls.Landscape` and `.Portrait`),
  "the brief's 23" cites the plan's Task 3; a stamped Progress entry. The task-2 file: the blank line
  before its fix-round entries removed.
- ~2026-10-15 14:52 CDT: the plan's "Run outcome (2026-10-15)" section, before Task 1 (34 lines, so every
  cited line moved by 34; each one printed and checked against what the item amends). Beyond the brief's
  list: pre-flight M-3 and Task 3's ruling 3, both cited by the committed task files. The brief's "plan
  346–387" for the Task 1 review is Task 1 brief numbering; the plan's own lines are `Place.__post_init__`
  and `Facts.__post_init__`'s block.
- ~2026-10-15 14:53 CDT: `uv run pytest -q` (3.13.16): 593 passed, 2 skipped; `uv run --isolated --python
  3.11 pytest -q` (3.11.17): 593 passed, 2 skipped (590 + 3).
- 2026-10-15 14:54 CDT: read every change end to end (the diffs of the seven changed files). One source read
  went past the brief's allowance: a grep of the extracted `Core/Config.cpp` for the three free-keyed section
  names; nothing from it went into the docs, which rest on the design doc's row 7 and the stored scan.

## Open / blocked

- Nothing open for this wave. The user's decisions it leaves standing are in the task-3 file (the touch
  `Scale` defaults) and the final review's deferred minors.
