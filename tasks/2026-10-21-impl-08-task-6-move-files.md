# impl-08 Task 6: `reap apply --move-files` and the files-left warning

## Status: Done
Started: 2026-10-21 21:56 CDT · Updated: 2026-10-21 23:27 CDT
Review round 1 fixed and committed; the device check is the controller's.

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
  (DCIM, Download, Android, and the new folder's own parent) into `Emulators/PPSSPP`. *Round 1: too narrow (D);
  now one case of the shared-folder rule below, kept in `_left` so a root is never listed.*
- **The entry that holds the new folder is skipped** (`_names`), for a new folder inside the old one: `mkdir -p` makes
  it first, and `mv` would move it into itself.
- **A folder `ls` refuses is that app's problem**, not a device stop. Why: `plan` turns any other DeviceError into a
  stop for the device; a count that can't be taken shouldn't stop the device's whole plan. *Round 1, the
  controller's ruling: a note without the flag; with it, a problem, and the key or pick is held.*
- **`apply` keeps to the moves `plan` listed** (by place, old and new); another fails with `moving <old> to <new>: not
  in the plan; run plan again`, the existing pattern for files and instructions. *Round 1 (A): it also holds the
  key or pick now; before, the key was written and the save stranded.*
- **"1 file" / "2 files"**, not the brief's fixed "files". Why: the step already writes "wrote 1 key". *Round 1:
  "items", since the count is entries (folders too).*
- **Without the flag, `apply` adds no outcome for the files left:** it prints the plan, warning included, before it
  asks. Rejected: a second copy as an outcome (the doc's "repeats the warning" is met by the printed plan).

Round 1 (the controller's rulings on the review; the cases are in Progress, 23:18):

- **Shared-folder rule (C, D):** a move is refused with a note when `old` is, or holds, one of your folders
  (`_yours`: every `folders.*` value, the device's and each app's, and each app's `data_folder`) or a place of
  any app in this run (`AppWork.located`, from `Reads.found`) that isn't the moving place, isn't inside it by its
  facts (`places.within`, so ES-DE's `es_settings.xml` doesn't block its data folder), and isn't moving to the
  same folder (`AppWork.moving`). A path inside `new` never blocks: the nested-new skip handles it. The pass runs
  in `plan` once every app is worked out (`_refusals`), and again in `apply` against the plan's other apps and
  this app's recompute. A move refused in both is just the note, and the key is written. A planned move that
  apply now refuses fails, and holds its key or pick.
- **One `held` map in `_apply_app`** (new folder → why), in place of `unmoved`/`unmade`: mkdir failures, refused or
  partial moves, unplanned moves, a refused close. `_keeping` drops held keys, and a held pick fails with the
  reason and isn't recorded.
- **Partial moves (B):** `_move` carries on past a refused item while the device answers. The outcome names
  what moved and what didn't (`moved a.srm, c.srm; b.srm didn't move: <why>`); a lost device stops it there.
- **A refused close** is its own outcome (`closing the app: <why>`); that batch's moves are not attempted, and are
  held.
- **Pending pick (E):** a pick whose instruction is recorded for this install, whose place's marker is in your
  folder, and whose place is still located elsewhere (grant or `at`) is pending (`_picked_before`). No
  FolderMove, no reads or writes of files inside it (`_files` skips them via `within`), and one note.
- **The fake's `ls -A1` lists folders too, and `mv` moves a folder's subtree**, as the device does. So the ES-DE
  test now moves `settings/` with `es_settings.xml` in it.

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
- 2026-10-21 23:18 CDT: review round 1 (the controller's reviewer, scratch tests in `sdd-task6/../review6/`), each
  reproduced here:
  - (A) a move `apply` found unplanned still wrote its key: `savefile_directory` went to `Save Files`, the save
    stayed in `RetroArch/saves`, and the next plan was empty;
  - (B) a refused `mv` mid-folder left `a.srm` in the new folder with the key unwritten, and the outcome named
    nothing;
  - (C) two keys at one folder (`Shared`), only `folders.states` changed: both the save and the state moved to
    `Save States`;
  - (D) PPSSPP's memstick as a grant on `Emulation`: `Emulation/ES-DE` and `Emulation/roms` moved into
    `Emulation/PPSSPP`. The root guard was too narrow;
  - (E) ES-DE after its data moved and before the pick: plan 2 listed `InputSwapButtons (absent) -> 'true'`, and
    apply 2 said "open esde once".
- ~2026-10-21 23:20 CDT (between the 23:18 and 23:27 stamps): RED. 12 tests failed in `test_settings_step.py`: the
  rewritten move tests, three new ones (a refused close, a shared folder, a memstick holding other folders), and
  the ES-DE test run twice.
- 2026-10-21 23:27 CDT: GREEN. The 74 tests in `test_settings_step.py` and `test_settings_places.py` pass. The full
  suite passes on both Pythons, 1085 passed and 1 skipped each. The reviewer's five scratch scenarios re-run as
  ruled:
  - (A) the key is unwritten, and the next plan lists the move;
  - (B) a.srm and c.srm moved, b.srm stayed, the outcome names them, and the key is unwritten;
  - (C) a note, no `mv`, and the states key is written;
  - (D) a note, no `mv`, and the pick is listed;
  - (E) plan 2 gives the note and no lines, and apply 2 has no outcomes.

  Docs: `writing.md` ("items", the shared-folder rule, held keys and picks, before you pick), `spec.md` feature 10,
  `install.md`, `architecture.md` rows. Backlog: the review's three deferred items added (`mv -n`, round trips per
  item, the volume-root regex's other spellings).

## Open / blocked

- The device check (a file in `Save Files`, `folders.saves` changed, `plan`'s warning, then `apply --move-files`) is
  the controller's, per its run record.
- Not checked on a device: toybox `ls -A1` output when it isn't a tty (assumed one name per line), and `mv` across
  volumes for a folder setting moved to an SD card. Both are lines in `tasks/backlog.md` (Waits on the user).
