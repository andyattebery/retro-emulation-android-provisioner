# The deadline review's findings in the scanners

## Status: Done
Started: 2026-12-25 16:42 CST · Updated: 2026-12-25 16:52 CST
Every finding reproduced and is fixed with a test; all nine reviewed releases still reproduce their stored scans.
On the branch, waiting for the orchestration session's check and merge.

## Goal
Fix, each with a test that failed first, what `tasks/2026-12-24-review-of-the-deadline-work.md` found in `src/reap/scan/` and
`docs/topics/scanning.md`: A8's four places, the doc rows C2, C4 and C11, and E's planted faults in `src/reap/scan/` that no test
noticed (`shaderpack.py`'s `textures` and a declaration's text). Every reviewed release must still reproduce its stored scan.
Branch `claude/review-fixes-scanners-e5cde0`; the orchestration session merges.

## Decisions
- **Stop, not follow, for all four.** No reviewed release has any of the shapes (counted over every file the `#if` reader
  walks in the five apps that use it), so a stop costs nothing today, and following them would be code nothing runs.
- **A `#define` counts in a branch the build doesn't take too.** What stands above the lines read isn't evaluated, so the reader
  can't always say which branch holds. A false stop is loud; a false fact isn't.
- **`Android.mk` is read by what is allowed, not by what is refused.** Listing `filter-out` would leave `patsubst`, `eval` and
  `foreach`. The three function calls the file has are named whole, and any line that isn't an assignment, a conditional
  or one of its two includes stops the scan. The shell command in `test_the_build_file_reader_follows_makes_conditionals`
  became the real file's, since a made-up one is now refused.
- **ARMSX2's save is matched whole.** The place picked has to reach the save as it is, with only the two tests the real rows
  have before it: "is the value already set" and "is it Custom", the choice after the last.
- **The doc rows are fixes to the doc.** For C4 the code is right: `configuration.md` ("Validation") says the same as
  `resolve.py`, and `test_every_built_in_shader_name_is_right_for_the_stored_facts` holds the built-in looks. Nothing for F4.

## What each finding was
Each was reproduced by editing the real source file in memory and scanning it, before and after.

| finding | seen before | now |
|---|---|---|
| A8, `armsx2settings.py` | four edits (another index, one preset guarded out, `it` guarded, `it` looked up in a list): no stop, same facts | each stops at the row's line |
| A8, `hakux.py` | `.not()`, `+ 1` and a second line `&& ...` after the default: no stop, label kept | each stops at the property's line in `AppPrefs.kt` |
| A8, `retroarch.py` | `-UHAVE_VULKAN`, `filter-out` into `LOCAL_CFLAGS`, an `include`: no stop. `filter-out` into `DEFINES` already stopped | each stops at its line; so do `-U NAME`, `-D NAME`, other make functions, `LOCAL_CFLAGS` set again without its names, a second module, and `-U` or `include` in `Application.mk` |
| A8, `cpp.py` | `#define HAVE_WASAPI` and `#undef HAVE_VULKAN` above the `#if`s: no stop. A commented-out `#endif` made `video_driver` `vulkan` on the test tree, not `gl`; one lone `#if` or `#else` stopped, naming something else | each stops, naming the line |
| C2 | `scanning.md` said the shader presets aren't written | says which ones are |
| C4 | said twice that a look is checked when a config loads | one a tier of yours touches; the built-in ones by a test |
| C11 | `hdrRows()` on ARMSX2's tab and in an `if` of hakuX's list: no stop. A withheld name not in `config.global`, put in `SECRETS`: another stop | both said |
| E, `shaderpack.py` | `textures` out of the report, and a declaration's text stripped: 52 tests passed | three tests fail for the first, one for the second |

Missed by the review, same cause, fixed here: a `#define` in a block comment took away a real default (`fps_show`), and a
`SETTING_` line in one was still recorded as a key.

## Progress
- 2026-12-25 16:42 CST: baseline on `e57f6ad`: `reap-scan apps scan --reviewed` reproduces all nine stored scans.

- 2026-12-25 16:52 CST: all fixed, tests first (the new ones failed before each fix). Both suites: 2545 passed, 1 skipped, on 3.13 and on 3.11 (2490 before). `reap-scan apps scan --reviewed`, one run per app side by side: all nine reproduce.

## Open / blocked
Three small shapes, in `tasks/backlog.md` under "From the scanner fixes".
