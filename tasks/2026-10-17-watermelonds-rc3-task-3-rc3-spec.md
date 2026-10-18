# watermelonds-rc3 task 3: the BIOS pick in two shapes; the fork's `Spec` at rc3

## Status: Done
Started: 2026-10-17 23:43 CDT · Updated: 2026-10-17 23:51 CDT
`android.BiosPick` reads a BIOS folder picked on a screen (`app:consoleType`) or by a picker a fragment launches
whose folder is a JSON profile's `directoryUri`; the fork's `Spec` names both shapes for the DSi folder, lists rc3's
four new marked files, and its made-up tree is rc3's (71 keys in 9 places). Whole suite 756 passed, 1 skipped on 3.13
and 3.11. melonDS 2.0.1 and WatermelonDS 0.8.0.rc2 reproduce byte-identically offline; rc3 scans with the expected
12 added, 2 changed. Committed on `watermelonds-rc3` with this file.

## Goal

Task 3 of the WatermelonDS 0.8.0.rc3 plan, run as a subagent on branch `watermelonds-rc3`: `android.BiosPick`, so a
BIOS folder is read as a screen picker (`app:consoleType`) or as a picker a fragment launches in code whose folder
is kept in a JSON profile string; the fork's `Spec` and made-up tree in rc3's shape (version `0.8.0.rc3`, 71 keys in
9 places). Brief: SDD workspace `task-3-brief.md`. The stored scans don't change: melonDS 2.0.1 and WatermelonDS
0.8.0.rc2 reproduce byte-identically offline; rc3 scans with the expected diff.

## Decisions

- Controller rulings R-1 (the fork's `FILES` gain `InGameLockedSwitchPreference.kt`, extending `SwitchPreference`),
  R-2 (no `system_app_log_file_enabled` assertion or strings: the made-up tree never declared that key), R-3 (the
  multi-select goes before `PREF_INPUT`'s `</PreferenceScreen>`), P-3 (`BiosPick` not in melonds.py's `__all__`),
  P-4 (the sweep test's Step 2 failure is the DSi-pick ScanError).
- **`InGameLockedSwitchPreference.kt`'s default style attribute** (`androidx.preference.R.attr.switchPreferenceStyle`)
  comes from the rc3 clone's file, read only: the facts quote just the header's last line, and copying
  `LOCKED_LIST_KT`'s `dialogPreferenceStyle` would have made up a value.
- **The freedreno strings carry no `translatable="false"`:** F8 notes it for `fd_dev_features` only, and the scan
  doesn't read it, so none rather than a guess for the other two. The freedreno `PreferenceScreen` takes the brief's
  attributes (key, title, `persistent="false"`), not F8's layout and summary, which the scan skips with the element.
- **The new rows sit at the end of each fork screen** (or of `PREF_SYSTEM`'s appended block), not at rc3's line
  positions: the readers don't depend on order, and the fork's screens are flat where rc3 nests some in categories.
- **`bios()`'s one loop** checks each console's getter where its shape is found; the old code checked both getters
  before either picker. No test depends on the order (melonDS's two BIOS-error tests each break one console).

## Progress

- ~2026-10-17 23:47 CDT: Steps 1–2: the fork's tree in rc3's shape and the five tests in
  `tests/test_scan_watermelonds.py`. `uv run pytest -q tests/test_scan_watermelonds.py`: 23 failed, 4 passed. Every
  scan of the default tree stops on `app/src/main/res/xml/: no screen picks the DSi BIOS folder (app:consoleType)`,
  the sweep test included (P-4); the screen-shape test gets past `bios()` and stops on the sweep's 4 unlisted files
  (FreedrenoSettings, FirmwarePreferencesFragment, FreedrenoRestartDialog, SystemPreferencesFragment).
- 2026-10-17 23:50 CDT: Steps 3–5: `BiosPick`, `Spec.bios_places`, `bios()`'s one loop over the two shapes; both
  `Spec`s; the fork's four unread entries, the Input reason, `beyond`'s wfcsettings.bin, the docstring. The four
  scanner test files: 127 passed (Task 2's 121 in the three scanner files, +5, and test_scan_apps's 1).
- ~2026-10-17 23:50 CDT: Step 6: the WatermelonDS DSi case in scanning.md's Places cases. `tests/test_docs_terms.py
  tests/test_architecture.py`: 4 passed.
- ~2026-10-17 23:51 CDT: Step 7: `scratchpad/task3/offline.py` (Task 2's, extended with an optional rc3 tree and a
  per-key diff with type, default, label and `where`), from the worktree:
  - `melonds 2.0.1: 60 keys in 7 places; byte-identical`
  - `watermelonds 0.8.0.rc2: 129 keys in 9 places; byte-identical` (added 0, changed 0, removed 0; places equal)
  - `watermelonds 0.8.0.rc3: 141 keys in 9 places; DIFFERENT`, no ScanError: added 12 (`dsi_profiles`,
    `input_cycle_layout_ids`, `rom_covers_enabled`, `rtc_offset_minutes`, `screenshot_directory`, `sync_rtc_on_resume`,
    the three `video_freedreno_*`, `video_low_latency`, `wfc_settings_dir`, `wfc_settings_file`), changed 2
    (`dsi_bios_dir` picker_uri with label "DSi BIOS directory" → string_set, no label, at the repository's :601;
    `system_app_log_file_enabled`'s label "Write app log to ROM folder" → "WatermelonDS Log"), removed 0; places
    equal.
- 2026-10-17 23:51 CDT: Step 8: `uv run pytest -q` 756 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q`
  756 passed, 1 skipped.

## Open / blocked

- Nothing for this task. Task 4 scans and accepts the real rc3 release.
