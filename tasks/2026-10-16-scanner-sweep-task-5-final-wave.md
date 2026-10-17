# scanner-sweep task 5: the final review's fix wave

## Status: Done
Started: 2026-10-17 01:05 CDT · Updated: 2026-10-17 01:26 CDT
Every item of the wave is in (code C1–C5, docs D1–D7, the plan copy); no scanner's output changed: offline
`melonds: 60 keys in 7 places; byte-identical` and `watermelonds: 129 keys in 9 places`. Whole suite 738 passed,
1 skipped on 3.13 and 3.11. Committed on `scanner-sweep` with this file. WatermelonDS's stored scan and mapping are
untouched: the re-accept is the user's decision.

## Goal

The final fix wave of the scanner-sweep plan, run as a subagent on branch `scanner-sweep` from `3c6b264`: apply
every ruling of the final whole-branch review in one pass (code C1–C5, docs D1–D7, the accepted plan's copy) and
commit. The item list is the SDD workspace's `final-wave-notes.md`. No scanner's output changes: the offline runs
must still give `melonds: 60 keys in 7 places; byte-identical` and `watermelonds: 129 keys in 9 places`.
WatermelonDS's stored scan and mapping are not touched (the re-accept is the user's decision).

## Decisions

- **The sweep checks the build in a first pass, then sweeps files in a second** (C3's "the build-shape errors stay
  single and come first"). Before, a module's unnamed source set was raised only when the loop reached that
  module, after earlier sets' files had been swept; now no file is read for its marker until every module and
  set is accounted for. One assertion pins it: a marked unlisted file and an unnamed set give the set's error.
- **The message names the marker as the `Spec` writes it** (`sharedpreferences`, lower case): that is the text
  that matched. Several files matching different markers would give `touch a or b` in the `Spec`'s order; no
  `Spec` has two markers today, so this is a join, not a branch.
- **Line numbers come from one `splitlines()` per file**, for both the first marked line and the first getter or
  setter, as `code_keys` numbers its lines; `_CALL` can't span lines, so the first matching line holds the first
  match in the text.
- **Two getters get the multi-line form too** ("N files hold a preferences getter or setter the scanner doesn't
  read:" then a path per line): the notes give the shape for unlisted files and say every opened-file getter is
  collected, so the same shape. One assertion pins it, since no case in either clone reaches it.
- **C2's test** (`test_the_backup_manager_is_read_with_its_restore_loop_skipped`): a getter added outside `restore`
  joins the keys, and a literal key inside `restore` is a scanner problem at its line. The first assertion fails
  while the file is unread (`StopIteration`).
- **D6's General reason**: the notes' clause is inserted after "declare", the rest kept: "a screen fragment: it
  reads by keys its screens declare, and ra_hardcore_enabled, a key another screen declares, and writes none".
  The helper's reason is the notes' text verbatim, which drops the old "persists picker grants and" (the helper
  is still read for its `persistDirectoryPermissions(` token through the `Spec`'s `grant_tokens`).
- **C5's line**: "the Android frontend's private SharedPreferences: the scanner names only global_config_enable
  there, as what moves retroarch.cfg". The module calls it "the private preference global_config_enable"
  (`_config_file`'s docstring) and records it as `Mover("preference", name="global_config_enable")`; the source
  at the stored commit (`69a4f0e`, read from the local cache without a lazy fetch) opens it with
  `PreferenceManager.getDefaultSharedPreferences` and reads other keys (`libretro_path`, `audio_latency_auto`)
  the scanner doesn't name.
- **D2's floor checked against the release notes on this machine** (`/opt/homebrew/share/doc/git-doc/RelNotes`):
  `--no-lazy-fetch` is in 2.45.0's notes, `--refetch` in 2.36.0's.
- **D4 and D5 change the sweep paragraph's first sentence too**: it said "every class that touches them names the
  type, an accessor of it or the opener call", which D5's new clause (type inference can hide the type)
  contradicts. It now says a file that names the type, an accessor named for it or the opener holds the marker.
- **spec.md's Maintenance promise changed by one phrase**, beyond the notes' list: "that no other file the release
  builds touches that mechanism" became "... bears that mark", for the same reason (D5 says an unmarked file can
  touch preferences unseen, so the old promise was false). Spec first, per the project's CLAUDE.md.
- **The plan copy**: Tasks 1–4 mirror what each task committed by the end of its own fix rounds (the code blocks
  are the committed `gitcache.py` and `test_scan_git.py`, and `android.py` and `test_scan_android.py` at
  `3c6b264`; the reasons and `unread` lists as Task 3 committed them), and the counts are each task's. The wave's
  changes, which reverse Task 3 Step 1's outcome for melonDS's backup manager and reword three reasons, go in a
  new section, "The final fix wave", after Task 4 with three ticked steps, so Task 3's text stays true of Task 3
  and the copy doesn't contradict the code. Beyond the notes' numbered items, so the ticks are honest: Task 4
  Step 4's file list and message are the committed ones (the data files wait with Step 1); Task 4 Step 3 lists
  the doc places it changed; the header, Global Constraints and Task 3's Interfaces drop the "if Step 1's branch
  adds the backup manager" conditionals; Tech Stack states the 2.45 floor; `reap.scan.tree` imports
  `reap.errors` only; `paths` takes the paths that start with the prefix; the parked list gains the gitlink note
  the ledger's final-review triage assigns to it.

## Progress

- 2026-10-17 01:15 CDT: code items done. C3/C4 tests first: the existing `match=` patterns take the new messages
  (`path:line`, the marker as the Spec writes it), one assertion that the build's problem wins over a file's, and
  two new tests; `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py`
  `9 failed, 99 passed` (each on its own shape: the old message, `DID NOT RAISE ScanError` for `includeBuild`, the
  one-file message where two were expected, the file's error where the set's was expected). `sweep` rewritten,
  `scan` lists paths first (C1): `108 passed`. C2: the `SettingsBackupManager.kt` fixture and its test first,
  `uv run pytest -q tests/test_scan_melonds.py tests/test_scan_watermelonds.py` `1 failed, 71 passed`
  (`StopIteration`: the file was still unread); then `BACKUP_MANAGER` in `android.py`, both apps importing it,
  melonDS's `CodeFile(BACKUP_MANAGER, skip=("restore",))`: the four scanner files and `test_scan_apps.py`
  `110 passed`. Offline (the Task 3 runner): `melonds: 60 keys in 7 places; byte-identical`, `watermelonds: 129
  keys in 9 places` (the one added key against the stored scan is still `video_vulkan_fastpath_enabled`); 17 and
  28 marked files, melonDS's backup manager now a code file. Neither clone's `settings.gradle.kts` holds
  `includeBuild`. C5 and D6's strings in.
- 2026-10-17 01:19 CDT: docs D1–D5, D7 and spec.md's phrase; `uv run pytest -q tests/test_docs_terms.py
  tests/test_architecture.py` `4 passed in 0.09s`. Whole suite `738 passed, 1 skipped` on 3.13 and 3.11. The plan
  copy edited by a scratch script over line ranges, each range checked by its first line (no test reads
  `plans/`); 29 plan steps ticked, Task 4 Step 1 open with its sentence, three wave steps ticked.
- 2026-10-17 01:24 CDT: after reading the sweep again, one `splitlines()` per file serves both line numbers and
  the built folders become one tuple; one assertion added for two opened-file getters. A probe (scratch, not
  kept) of `melonds.scan` over a `GitTree` on a logging cache: the calls start `['fetch_files', 'paths', 'read']`,
  one fetch, 27 keys (C1). Final runs:
  - `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_git.py`: `121 passed in 2.20s`
  - `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`: `4 passed in 0.10s`
  - offline: `melonds: 60 keys in 7 places; byte-identical`; `watermelonds: 129 keys in 9 places`
  - `uv run pytest -q`: `738 passed, 1 skipped in 4.49s`
  - `uv run --isolated --python 3.11 pytest -q`: `738 passed, 1 skipped in 4.43s` (735 + the `includeBuild`
    test, the every-file test and the backup-manager test)

### Every item

| item | what changed |
|---|---|
| C1 | `android.scan` calls `tree.paths()` first when `spec.markers` is set (android.py:172–173) |
| C2 | `BACKUP_MANAGER` at android.py:66; melonds.py imports it (:21, `__all__` :53), reads it as `CodeFile(BACKUP_MANAGER, skip=("restore",))` (:73), its `Unread` entry gone, its docstring names it (:5–6); watermelonds.py imports it (:27) and drops its own; `tests/melonds_tree.py` `BACKUP_MANAGER_KT` (:721) in `FILES` (:944); test at test_scan_melonds.py:220 |
| C3 | `sweep` (android.py:620–686): build first, then one ScanError with every unlisted marked file and every opened-file getter, `path:line`, the marker named; tests: patterns updated in the three scanner test files, the build-first assertion, `test_the_sweep_reports_every_file_at_once_each_with_its_first_marked_line` (test_scan_android.py:600) |
| C4 | `_INCLUDE_BUILD` (android.py:41) and its error; `test_an_include_build_is_a_scanner_problem` (test_scan_android.py:568) |
| C5 | retroarch.py:31–35, the third `BEYOND` line |
| D1 | scanning.md:532–534, three rows in place of one |
| D2 | scanning.md:507–511, the 2.45 floor with both reasons; the parenthetical right after `git` |
| D3 | scanning.md:377–381, the sweep's findings and a one-go fetch that fails or leaves a file missing |
| D4 | scanning.md:539–552, the sweep paragraph |
| D5 | scanning.md:559–561, the residual's type-inference clause; spec.md:277–279, "bears that mark" |
| D6 | melonds.py:115, watermelonds.py:135–136 |
| D7 | architecture.md:161, the git row |
| plan 1–11 | `plans/2026-10-16-scanner-sweep.md`: Task 1 Steps 5–7, 11, 12; Task 2 Interfaces and Steps 1, 3–6; Task 3 Files, Interfaces, Steps 1, 2, 4–8; the counts 716, 730, 735, 735; the header sentence; the ticks; the wave section |

## Open / blocked

- **The user's decision, unchanged by this wave:** WatermelonDS's re-accept (rc2 regenerated, rc3, or the receiver
  off the branch); the branch holds the receiver without its stored scan.
- A multi-line scanner problem renders under the report's 4-space item indent with its own 2-space lines
  (compare.py's `render` indents only the first line); readable, not aligned. Not among the wave's items.
