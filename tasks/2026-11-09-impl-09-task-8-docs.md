# impl-09 Task 8: docs

## Status: Done
Started: 2026-11-09 01:56 CST · Updated: 2026-11-09 02:50 CST
The docs say what Tasks 1–7 built; review fix round 1 done (a by-hand app's system-settings note, devices.md checks
16–18, wording); both suites green; committed on `impl-09-scoped-files`.

## Goal
The docs say what Tasks 1–7 built (the folder table, `es_gamelist_xml`, scoped instances, ES-DE's per-system emulator,
core facts, RetroArch's per-core and per-system files), spec Status first, then the topic docs, architecture.md, and
the backlog. Brief: `.superpowers/sdd/impl-09-scoped-files/task-8-brief.md`.

## Decisions
- configuration.md has no "systems' folder sentence" (grepped every `folder` in it). The sentences that say where a
  system's folder comes from are settings.md "Folders" (`folders.roms` laid out as ES-DE's system folders) and spec
  feature 4's why ("the same IDs name the ROM folders in a later revision"), which the folder table contradicts (IDs
  map to ES-DE's folder names, `nintendo_snes` → `snes`). Both edited; configuration.md gets only the options lines.
- Spec Status doesn't list per-game files or remaps as "not built": no feature promises them (no config key writes a
  game's file). writing.md says reap reads a game's override and never writes it; the backlog carries both.
- The brief's backlog line numbers are main 959a846's (design time): 138–142 is now 151–155, 157–158 is 170–171,
  162–164 is 175–177, 222–224 is 235–237.
- "Running it: the four new commands": the parser has three (`cores scan`, `cores accept`, `folders import`); the
  table lists those three.
- writing.md's "ES-DE and RetroArch's cores" keeps its heading (four docs and two code docstrings link
  `#es-de-and-retroarchs-cores`) and gains two subsections, "A frontend's emulator for each system" and "RetroArch's
  per-core and per-system files", so settings.md and scanning.md can link the half they mean.
- The cp-created file's owner: writing.md 5.4 says it's the shell user's and that saving over it is unchecked; the
  check goes on the backlog, not as a devices.md open check (the brief names the backlog; devices.md isn't in its
  file list).
- Backlog, past the brief: the 2026-10-14 esde-scanner line under "Waits on the user" ("how reap depends on
  copy-library for ES-DE's systems and layouts … nothing in docs/ says yet") leaves: design decision 3 answered it
  (imported, not a dependency; reap's system list stays, the import refuses a layout that differs) and scanning.md
  "The folder table" now says so; the dependency-when-published half is the 2026-11-08 line. Two lines naming "the
  core-scans plan" are retargeted to the core options plan (impl-09 built the core scans), and the set-of-folders
  line's "impl-09 or the WatermelonDS work" loses impl-09, which didn't take it.
- retroarch.md's opening said each core's options are written like every app's and that RetroArch's mapping names
  the files at scanning.md#cores; the Cores section no longer says that, so the sentence now points at writing.md's
  RetroArch subsection and says core options aren't written yet.

## Progress
- 2026-11-09 01:56 CST — brief, design and plan read; the run's ledger and Tasks 1, 3, 4, 7's doc leftovers read.
- 2026-11-09 02:06 CST — the code behind each sentence read (step.py `_scoped`/`_layered`/`_core_files`/`_layers`/
  `_frontend`/`_files`/`_write_files`, wanted.py, places.py, files.py, formats.py's gamelist handler, scan/cores.py,
  folders.py, cli.py, appdata.py's emulator checks). spec.md: Status, feature 4's why, feature 13's list and why,
  feature 14's How.
- 2026-11-09 02:20 CST — writing.md (step list, sample lines at 24 wide with a core and a gamelist line, the `set`
  bullet, the file route 2/4/5, files that don't exist yet, where a place is now, the cores section rewritten, the
  formats, safety), scanning.md (intro and parts, the `{controller}` note, Systems, the mapping table and prose, Cores,
  The folder table, Running it), settings.md, configuration.md, retroarch.md, architecture.md, backlog.
- 2026-11-09 02:25 CST — `tests/test_docs_terms.py tests/test_builtin_data.py tests/test_architecture.py`: 26 passed;
  the not-built grep: 7 hits, each still true (import/automation ×4, list key, core options ×2); every in-docs anchor
  resolves (a scratch checker; the one miss is architecture.md's link into `plans/`, outside docs/). Both suites:
  1205 passed, 1 skipped on 3.13 and on 3.11.

- 2026-11-09 02:45 CST — review fix round 1 started: one Critical (a `by_hand` app's `systems.<s>.settings` got no
  note, though settings.md and writing.md promise one), one Important (the new device dependencies only on the
  backlog), five wording items.
- 2026-11-09 02:50 CST — fixed. Code: `_no_folder_notes` (step.py), a pure helper `_layered` and `_work`'s by-hand
  branch both call; test `test_a_by_hand_apps_system_settings_are_noted_and_its_instructions_keep_the_apps_values`
  (red first: `plan.notes == []`). Docs: devices.md checks 16–18, named from writing.md and the backlog; writing.md's
  gamelist-beside-ROMs, empty-gamelist and no-`<gameList>` sentences, the own-files guard said as the code does it,
  the cores section's intro; scanning.md's reason remaps aren't written; the core-options refusal kept in
  configuration.md only, the others one clause and a link. Checks: docs-terms, builtin-data, settings-step 107
  passed; both suites 1206 passed, 1 skipped.

## Decisions (fix round 1)
- The review's item 5 said "the notes from that work still print". They don't when the work wants a change:
  `_scoped` (step.py:626-628) returns the one own-files note alone, dropping the others. writing.md says what the code
  does: one note in their place when a change is wanted, the work's notes as usual when none is.
- devices.md check 16's "if it fails" names a direction (another way to create the file, such as asking you to save
  it once in the app), as the other checks' last column does; it's a direction, not a decided design.

## Open / blocked
- Nothing of this task's. The ledger's deferred minors from Tasks 1–7 are the run's, for the controller's backlog pass.
