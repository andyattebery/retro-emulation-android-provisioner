# impl-08 Task 6: `reap apply --move-files` and the files-left warning

## Status: Done
Started: 2026-10-21 21:56 CDT · Updated: 2026-10-21 22:15 CDT
Built, tested on both Pythons, docs as built, committed in two commits; the device test is the controller's.

## Goal

The last task of impl-08 (skippable; the user asked for it). When a folder setting moves a place (a key move or a
picker instruction) away from a folder that holds files, `plan` warns how many files the app won't see; with
`reap apply --move-files`, `apply` moves them into the new folder first, never overwriting a name already there.
Brief: the controller's `sdd-task6/task-6-brief.md`; global constraints in `sdd-task6/constraints.md`.

## Decisions

Case set first (the five shipped stored scans, every place a folder setting moves by a key or a pick):
RetroArch `saves`/`states` (key; `at` `data/saves`, `data/states`), ES-DE `data` (picker; `at` `shared/ES-DE`, holds
`settings/es_settings.xml`, a file reap writes) and `roms` (picker; `shared/ROMs`), PPSSPP `data` (picker, then
first_run; `at` `shared` under path access = **the volume's root**), melonDS/WatermelonDS `saves` (picker;
`app_external/saves`), `roms`/`bios_*` (picker; `at: none`, so no old path). Each decision below answers one of these.

- **`FolderMove` gained a sixth field, `by` (`key` | `picker`),** beyond the brief's five. Why: the two kinds go at
  different points of `apply` (next bullet), and a key move is only valid when its key is written. Rejected: telling
  them apart by comparing `new` with the kept files' key folders (works for the case set, but implicit).
- **A key's files move before its file is written; a pick's after the app's files are written, before the pick is
  listed.** Why: ES-DE's and PPSSPP's data folders hold files reap writes (`es_settings.xml`, `controls.ini`). Moving
  first would leave the write aiming at a path that has just moved (MissingFile). Moving after carries the written
  file along. A key move must precede its key: once the key points at the new folder, reap no longer sees the old one.
- **A key move counts only when its KeyChange reaches `work.files`** (`_work` filters after `_files`). Why: a file
  that's nowhere, or waits for a pick, writes no key, and moving its files would strand them.
- **The app is closed once before anything moves** (`_Closing`, shared with `_write_files`), and `plan`'s
  closes-warning names an app whose files move. Why: a running app writes its saves to the old path on exit, after
  reap moved the older copy; the new folder would then hold the stale save.
- **A move that fails (refused) drops the key that would change that folder** (`_keeping`) and fails the pick (via
  `unmade`, so it isn't recorded and is listed again). Why: writing the key would point the app at a folder missing
  the files that didn't move, and the next `plan` would no longer see the old folder; not writing it leaves the
  warning to come back. A lost device: the rest of the app's moves, files and instructions are not attempted.
- **A volume's root is never moved from; `plan` notes it instead** (`is_volume_root`). Why: PPSSPP with all-files
  access locates its data place at `/storage/emulated/0`; the brief's rule would `mv` the whole primary volume
  (DCIM, Download, Android, and the new folder's own parent) into `Emulators/PPSSPP`.
- **The entry that holds the new folder is skipped** (`_names`), for a new folder inside the old one: `mkdir -p` makes
  it first, and `mv` would move it into itself.
- **A folder `ls` refuses is that app's problem**, not a device stop. Why: `plan` turns any other DeviceError into a
  stop for the device; a count that can't be taken shouldn't stop the device's whole plan.
- **`apply` keeps to the moves `plan` listed** (by place, old and new); another fails with `moving <old> to <new>: not
  in the plan; run plan again`, the existing pattern for files and instructions.
- **"1 file" / "2 files"**, not the brief's fixed "files". Why: the step already writes "wrote 1 key".
- **Without the flag, `apply` adds no outcome for the files left:** it prints the plan, warning included, before it
  asks. Rejected: a second copy as an outcome (the doc's "repeats the warning" is met by the printed plan).

## Progress

- ~2026-10-21 22:05 CDT (reconstructed: between the 21:56 start and the 22:09 stamp): RED. 10 new tests failed for missing behaviour: the brief's three
  (`test_a_folder_change_warns_about_files_left_behind`, `test_move_files_moves_them_before_the_key_is_written`,
  `test_apply_parses_move_files`, the last exiting on an unknown `--move-files`) and seven for the decisions above.
- 2026-10-21 22:09 CDT: GREEN. `places.py` (`FolderMove`, `is_volume_root`), `step.py`, `plan_apply.py`
  (`--move-files`), `tests/fakes.py` (`ls -A1`, `mv` onto a free path). `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`: 1082 passed, 1 skipped each (baseline 1072 + 10).
- 2026-10-21 22:15 CDT: docs as built: `spec.md` (Status; feature 10's line), `writing.md` (the plan's lines,
  Closing an app, Moving a place, Moving files when a folder changes, Errors, Safety), `cli.md`, `settings.md`,
  `install.md` (Safety rules), `architecture.md` (the `places.py`, `step.py` and `FakeDevice` rows). `backlog.md`: the
  Task 6 line removed; two stale line references fixed (`places.py:28-31`, `step.py:41`). Both suites re-run green.

## Open / blocked

- The device check (a file in `Save Files`, `folders.saves` changed, `plan`'s warning, then `apply --move-files`) is
  the controller's, per its run record.
- Not checked on a device: toybox `ls -A1` output when it isn't a tty (assumed one name per line), and `mv` across
  volumes for a folder setting moved to an SD card. Both are lines in `tasks/backlog.md` (Waits on the user).
