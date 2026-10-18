# impl-07 Task 6: the final fix wave after the whole-branch review

## Status: Done
Started: 2026-10-17 02:05 CDT · Updated: 2026-10-17 02:14 CDT
The ten findings are fixed in one commit on `impl-07-settings`; 757 passed, 1 skipped on 3.13 and 3.11 (754 + 3 new
tests; three more cases extend existing tests).

## Goal
Fix the ten findings of `.superpowers/sdd/impl-07-settings/final-fixes-brief.md` and nothing else: quote-it hints
for YAML-retyped values (1), the effective test pinning every level (2), a `device` group under top-level
`settings` (3), spec Status (4), architecture.md rows (5), settings.md's diff claim (6), a list key named as stored
in a mapping (7), settings.md's chipset-profile default (8), `reviewed` closed (9), scanning.md's config-load check
(10). Report: `.superpowers/sdd/impl-07-settings/final-fixes-report.md`.

## Case set (measured on the shipped data, 2026-10-17 02:06 CDT)
- Stored scans: 5. Enum keys with values: melonDS 16, WatermelonDS 26, PPSSPP 1 (ES-DE's one is `values_from`).
  Hex keys: PPSSPP 24, RetroArch 1. Run through `config/user.py`'s loader, exactly one stored enum value is
  retyped: WatermelonDS `frameskip_mode` `off` -> False.
- settings.json enums: 2 (`device.controller_mode` xbox/retro, `controls.layout` xbox/nintendo), all words.
- List keys: PPSSPP 3 (`PinnedPaths/Path{n}`, `PostShaderList/PostShader{n}`, `Recent/FileName{n}`); none elsewhere.
- Shipped mappings: 5, each `reviewed` with exactly release, commit, version.
- Apps whose mapping config load reads (`_check_data_folder`): only where the stored scan says the data folder moves,
  ES-DE and PPSSPP; RetroArch, melonDS, WatermelonDS are refused before the mapping is read.
- settings.json: 14 lines between the braces; the last has no comma.

## Decisions
- **Item 2, the old test's weakness confirmed and the new one checked against every order.** Each of the six
  system/core/app orders was patched into `effective` in turn (bytecode cleared each time: same size, same second
  would otherwise load the stale .pyc, which made the first try pass all six) and the test run: HEAD's test passes
  3 of 6 (systems>cores>apps, systems>apps>cores, cores>systems>apps); the new one passes only systems>cores>apps.
  `settings.py` restored; `git diff` empty for it.
- **Item 6 wording differs from the brief's parenthesis:** the brief's "and a comma on the line before it" is true
  only when the new setting goes last; inserted anywhere else it is one line with its own comma. The doc says
  "one added line and, when it goes last, a comma on the line before it, since JSON has no trailing comma".
- **Item 10 wording narrows the brief's "any app whose `data_folder` the config sets":** config load reads the
  mapping only for an app whose stored scan says its data folder can move (case set: 2 of 5). The doc says "where
  that folder can move, because it reads the mapping's refusals".
- **Item 1 doc sentence** sits after the existing hex sentence in the raw-key bullet and ends with an example
  (`an enum's off`), the one retyped stored value in the case set.
- **Item 7's helper renamed** `missing` -> `key_problem`: it now returns two kinds of problem.
- **Item 3's test asserts the whole message**, so it also proves `device` isn't reported a second time as an unknown
  group.

## Progress
- 2026-10-17 02:05 CDT Read the brief, the common notes, constraints, design; the code around each finding.
- ~2026-10-17 02:08 CDT RED: tests for items 1, 3, 7, 9 written; `uv run pytest -q tests/test_appdata.py
  tests/test_validate.py tests/test_resolve.py` -> 5 failed, 114 passed (the reviewed, setting-check, list-key,
  raw-value and device-inside-settings tests). Item 2's extension passes on the right code, as expected.
- ~2026-10-17 02:09 CDT Item 2 mutation check, as in Decisions: HEAD's test 3/6 orders pass, new test 1/6.
- ~2026-10-17 02:10 CDT GREEN: fixes in `appdata.py` and `validate.py`; the same command -> 119 passed.
- ~2026-10-17 02:12 CDT Docs: configuration.md, spec.md Status, architecture.md (3 edits, nothing between the
  layers markers, no scan row), settings.md (2), scanning.md (Checked when, not the owned sections).
- ~2026-10-17 02:12 CDT `uv run pytest -q` -> 757 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q` ->
  757 passed, 1 skipped; `tests/test_docs_terms.py tests/test_architecture.py` -> 4 passed.
- 2026-10-17 02:14 CDT Self-review of the diff; one code comment reworded; suites re-run before the commit.

## Open / blocked
- `Setting.check` adds the quote-it suffix for any int or float an enum refuses, as the brief says, so
  `controls.layout: 1` is told to quote it although `"1"` is refused too. Harmless today (both shipped enums are
  words); a numeric enum (`display.scale`) would make it read oddly for a wrong number.
- spec.md Status names the brief's two items left of feature 12; "Saves and states an app fixes stay where it keeps
  them, and `plan` says where" (feature 12, not built either) is not named. Left as the brief scoped it.
