# impl-09 Task 3: scoped instances through places, files and the settings step

## Status: Done
Started: 2026-11-08 23:36 CST · Updated: 2026-11-08 23:55 CST
Scoped instances located, read, compared, listed, matched and written (created when absent); 1141 passed, 1 skipped
on 3.13 and 3.11. Committed on `impl-09-scoped-files`. Nothing makes scoped changes yet: Tasks 4 and 7.

## Goal
A scoped place (`core_override`'s `config/{library_name}/{library_name}.cfg`, `gamelist.xml`'s
`gamelists/{system}/gamelist.xml`) expands to one file instance per scope value, located, read, compared and written
like any file, and created when absent. `Scoped` and `rescope` in `wanted.py`; `locate(..., scoped)`, the `_holds`
default fallback and the stale-grant rule in `places.py`; `Reads` keyed by `(name, scoped)`, `FileWork.scoped/shown`,
`same(..., below)`, `rewrite` creating in `files.py`; grouping, lines, apply matching, `_write_files` and `_closes` in
`step.py`. Brief: `.superpowers/sdd/impl-09-scoped-files/task-3-brief.md`.

## Decisions
- **Case set, from the shipped scans** (`uv run python` over `Apps().stored(app).facts.places`): 12 scoped places, 15
  `at` alternatives, in 3 apps: ES-DE `gamelist.xml` (1); PPSSPP `game_config`, `game_controls` (`{game_id}`, 1 each);
  RetroArch 9 places, 12 alternatives. 14 `when: key` alternatives, all RetroArch's (13 scoped + the unscoped
  `global_options`); every condition key has a stored default. So the `_holds` default fallback changes only scoped
  places in shipped data: `global_options` needs `global_core_options` true, its default is false, absent didn't hold
  before and doesn't now.
- **`Scoped.fill` scans the template, not the result**, with `\{(\w+)\}`: a value is never re-read as a placeholder,
  and the first placeholder without a value is the one named in the ValueError.
- **`locate` fills only the paths it uses** (the holding alternative, and the marker search's candidates), so a place
  whose first alternative holds `{controller}` refuses only when that alternative holds (core_remap with
  `input_remap_sort_by_controller_enable` on). `test_every_shipped_scoped_path_is_filled_or_refused` runs every one
  of the 15 alternatives with only its own conditions set: 7 fill, 8 refuse (`{controller}`, `{game}`, `{game_id}`);
  that test backs the design's "enforced" row for placeholders.
- **The pre-flight's ruling 2 was partly wrong:** the `context` helper answering like `FakeDevice.exists` keeps one
  test green (`test_a_grant_on_the_wanted_folder_is_that_place_and_a_marker_names_the_rest`, which lists files under
  its grants), checked by reverting the helper. Five others list grants with nothing under them
  (`test_ppsspp_data_picked_in_the_grant_table_is_that_folder`, `test_ppsspp_saves_inside_its_data_folder_stay_put`,
  `test_melonds_grants_with_no_marker_match_the_wanted_folder_or_stay_unknown`,
  `test_melonds_states_follow_saves_and_move_by_a_preference`, `test_a_folder_with_a_trailing_slash_matches_its_grant`):
  each now lists its granted folders in `exists`. No assertion changed: the fixture now says the folder is there,
  which the new rule makes part of "a grant". No step test needed a change for the rule: their grant folders hold
  files in `remote_files`.
- **`_holds`' absent key is `read_key`'s None**, which is also what an unreadable file gives. A `retroarch.cfg` that
  can't be read is its own problem; a core override would still locate by the default. Not split: the brief's rule,
  and `read_key` can't tell the two apart without a new seam.
- **`rewrite` checks a not-present scoped file is still absent** (`dev.exists`) before starting it empty. The brief
  says `data = b""` for any scoped not-present file; between apply's recompute and the write the app is still running,
  then closed, and writing.md's step 5.2 reads a file again after the close because closing can rewrite it. A file
  that appeared is read like any other (original kept), so reap never writes ES-DE's skeleton over a gamelist the app
  just saved. Cost: one `[ -e ]` per created file. Test: `test_rewrite_reads_a_scoped_file_that_appeared_since_it_was_planned`.
- **`shown_name(place, path, scoped)` is a module function in files.py**, used by `FileWork.shown`, `Reads.problems`'
  keys and `_files`' problem check, so the three agree.
- **`_files`' scoped path-None problem** reads `<app>: <place> for <label> is nowhere reap can see` (plus `looked` when
  the search looked), with no data_folder hint: the cause is the place's condition or base, not the data folder.
- **`_write_files`' launch** now needs an absent *own-keys* file (`file.scoped is None`); `first_run` is only ever
  set by one, so no shipped behaviour changes.
- **Step tests stand in for Tasks 4/7 with `per_core`**, a monkeypatch of `step_module.app_wanted` that appends
  `rescope`d KeyChanges for core_override. That exercises plan → apply → second plan for a scoped file end to end
  (listing, the 24-wide column, creating, one close, no original, quiet after) and apply's `(place, scoped)` matching
  (Snes9x planned, Gambatte at apply: "not in the plan"), which the brief's piece-level tests can't.

## Progress
- 2026-11-08 23:46 CST: RED: brief's tests written (wanted 2, places 3 + every-shipped-scoped-path, step 3 + 6 more
  driving the pieces); collection fails with ImportError on `Scoped` in all three files.
- 2026-11-08 23:49 CST: `Scoped`, `KeyChange.scoped/below`, `rescope` in wanted.py; `locate(..., scoped)`,
  `Located.scoped`, `_path`, `_value` (the default fallback) and the stale-grant rule in places.py. places RED was the
  three scoped tests' TypeError and the grant test's Old-ES-DE; green now: wanted 29, places 25.
- 2026-11-08 23:52 CST: files.py (`shown_name`, `FileWork.scoped/shown`, `Reads` by `(name, scoped)`, `same(below)`,
  `rewrite` creating) and step.py (grouping, `_files`, `_lines` 24 wide, apply matching, `_write_files`, `_write`,
  `_closes`). Before step.py, the Review Focus 5 test failed on `retroarch: core_override: …` for the shown name.
  Column widened in `key_of` (`line[59:89]`), two step literals and test_adding_a_setting's line.
- 2026-11-08 23:54 CST: `uv run pytest -q`: 1141 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q`: 1141
  passed, 1 skipped.

## Open / blocked
- **Docs (Task 8):** writing.md "Where a place is now" doesn't yet say a grant whose folder is gone is ignored, nor
  that a `when: key` on an absent key compares the stored default; "The file route" step 5 doesn't say a created scoped
  file is checked absent again after the close; the sample `set` lines still show the 16-wide column. Task 8's brief
  names "The file route" and the sample lines, not "Where a place is now".
- **A mapping route naming a scoped own-keys file** (`gamelist.xml`, `core_remap`) passes `check_mapping` (it checks
  `own_files`, which includes scoped ones) and would now raise ValueError from `locate` in `_files`. No shipped mapping
  does (routes name `controls.ini`, `es_settings.xml`, `retroarch.cfg`); Task 4's `emulator` block makes scoped
  KeyChanges. A `check_mapping` rule refusing a scoped file in a route or `binds` would close it.
- `step.py` grew from 756 to 771 lines.
