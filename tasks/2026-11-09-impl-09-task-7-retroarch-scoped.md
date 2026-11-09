# impl-09 Task 7: RetroArch's per-core and per-system settings

## Status: Done
Started: 2026-11-09 01:12 CST · Updated: 2026-11-09 01:49 CST
Built, reviewed, fix round 1 committed on `impl-09-scoped-files`; 1205 passed, 1 skipped on 3.13 and 3.11. One open
item for a ruling (PokeMini, below; on the backlog).

## Goal
`_scoped` in `src/reap/settings/step.py` gains the core and content-folder branches: for an app whose stored scan has
a `stack` place of scope `core` (and `content_folder`) taking its keys from a file the mapping writes (RetroArch's
`core_override`, `content_folder_override`, both from `retroarch.cfg`), the wanted cores' and enabled systems'
settings become file instances, each absent key compared as the file below's wanted value; the existing-files
listing (decision 4), the layered-files check (decision 7), the switched-off note, the no-facts note, and the "has no
file per folder" note for any app with a stored scan. Plus Task 4's two leftovers: the own-files guard skips own files
inside a `pending` place, and its note says "per-core and per-system files". Brief:
`.superpowers/sdd/impl-09-scoped-files/task-7-brief.md`.

## Case set (from `src/reap/data/`)
- RetroArch's scoped places: 9. Two are `stack` with `keys_from: retroarch.cfg`: `core_override`
  (`config/{library_name}/{library_name}.cfg`) and `content_folder_override` (`config/{library_name}/{content_folder}.cfg`),
  both `when: key` `auto_overrides_enable` = `true` (stored default `true`).
- Other apps' scoped places: ES-DE `gamelist.xml` (system, first, own); PPSSPP `game_config` (game, stack,
  ppsspp.ini) and `game_controls` (game, first). No other app has a `core` or `content_folder` place.
- Systems: 49; 33 on RetroArch over 24 cores; six cores serve more than one system (`genesis_plus_gx` 5; `fbneo`,
  `gambatte`, `mesen`, `mednafen_ngp`, `mednafen_pce_fast` 2 each). 16 on standalone apps (no core).
- Cores with stored facts: 24 of 24. Names with spaces or a hyphen include `Genesis Plus GX`, `FinalBurn Neo`,
  `MAME 2003-Plus`, `Beetle PCE Fast`.
- Folders table: 49 of 49 (`gb`, `gbc`, `snes`, `genesis`, `psp`, ...).
- What RetroArch's mapping writes: `retroarch.cfg` only (7 hotkey routes and the 4 face binds).

## Decisions
- **`switched_off(ctx, name)` in `places.py`** (public, beside `_holding`): None when `_holding` finds an alternative;
  else the first failing condition of the first `when: key` alternative, with the value read, unless an unknowable
  (private-file) alternative comes first; None for an absent value with no stored default. Why: the step needs the key and
  value for the note, and `_holds`/`_value` are places' rules; the step shouldn't reimplement them.
- **`below` holds no key move** (`_below` drops KeyChanges with a `folder`). The brief says "own-file KeyChanges";
  `rescope` drops key moves anyway, so the only effect is on the layered-files check: a game file setting
  `savefile_directory` isn't noted. Why: a key move is in `wanted` only on the run that moves the folder, so including
  it would note such a file on that run and never again; binds and hotkeys are in `wanted` every run. Pinned by
  `Zelda.cfg` in `test_a_game_override_that_sets_a_managed_key_is_noted_and_left` (mutation checked: with key moves in
  `below`, Zelda.cfg is noted).
- **A system file's `below` is `{**app_below, **core_below}`**: the core-level `app_wanted`'s values over
  retroarch.cfg's, key by key. With no `cores.<c>.settings` the two are equal (`effective` has no core source), so
  this is right whether or not the core file is managed; the per-key fallback covers a key the core level can't
  encode.
- **Only the core place's condition makes the switched-off note**; a `content_folder` instance isn't checked on its
  own. Both RetroArch places share `auto_overrides_enable`; a folder place that is off while the core's is on doesn't
  occur, and would surface as `_files`' "nowhere reap can see" problem, not silently.
- **The layered-files check reads only the core file's extension** (`.cfg`), from `located.path`, so no file name is
  in `reap.settings`; `.opt` core-options files beside them aren't read.
- **A core folder that can't be listed is a note** (`_listed`), and lists nothing: writing.md's Errors rule (a refused
  command fails what it was for) rather than a DeviceError stopping the device's plan. The config's core file is
  still managed; `_files` reads it as usual. Extra test.
- **`_names` reuses `_listing`**, the one `ls -A1` call, as the brief asks ("through `_names`'s pattern").
- **Task 3's `per_core` test re-pointed.** `test_a_scoped_file_is_listed_by_its_instance_created_by_apply_and_quiet_after`
  injected a core value of 97 with no config behind it; with decision 4 the written `Snes9x.cfg` is then managed from
  the config, and 97 is rewritten to 96, so its "quiet after" failed: correct behaviour, a stand-in that no longer
  agrees with the step. It now sets `cores.snes9x.settings.hotkeys.menu: east`; every assertion kept (one Snes9x
  line, 14 lines, the outcomes, the file, mkdir before cp, one close, originals, quiet after). The other `per_core`
  tests never plan a stand-in's file once it exists, so they stand; the section comment says so.
- **Pure helpers at module level** (`_written`, `_stacked`, `_runs`, `_cores`, `_below`, `_sets`, `_with_settings`),
  above `SettingsStep` as the module's other helpers are; device work in `_layered`, `_core_files`, `_listed`,
  `_layers` below `_scoped`.

## Progress
- 2026-11-09 01:20 CST: tests written (13 from the brief and the leftovers, plus 3 of mine: overrides off with nothing
  set is no note; a layered file reap can't read; a core folder it can't list); Task 4's pinned note reworded.
  RED: 13 failed, 67 passed (the false "aren't there yet" note in the pending test, no core lines, no notes).
- 2026-11-09 01:25 CST: `switched_off` in places.py; `_listing`, the pure helpers, `_scoped` with `pending`,
  `_layered`, `_core_files`, `_listed`, `_layers` in step.py. 2 failed: my `Odd.cfg` test lacked the core folder in
  `remote_dirs` (FakeDevice's `exists` prefix-matches files only), and the `per_core` test above. Both fixed: 80 passed.
- 2026-11-09 01:27 CST: case set checked: 49 folders unique, 24 library_names unique, 11 with a space or hyphen.
  One content folder equals its core's library_name but for case (below, Open). Full suites: 1201 passed, 1 skipped
  on both Pythons.
- 2026-11-09 01:30 CST: self-review: `switched_off` computed once per app, not per core; shadowed names in
  `_core_files` renamed; `_layers` guards on "nothing else listed". A direct `switched_off` test in
  `tests/test_settings_places.py` found a bug: the loop returned at the first failing `when: key` alternative though a
  later one held (remaps' second alternative with sorting by controller off). Fixed by asking `_holding` first and
  then stopping at an unknowable alternative; the test also pins the private-key and no-default cases.
- 2026-11-09 01:33 CST: full suites 1202 passed, 1 skipped on 3.13 and 3.11. Backlog line added (PokeMini).
  Committed `060b54d`.
- 2026-11-09 01:49 CST: fix round 1 (review: one Important, three Minors pulled in).
  (1) A core's or a system's value that can't be encoded was dropped silently (rescope keeps KeyChanges only). Now
  `_level_notes` adds each level's notes that the level below lacks, named by level (`retroarch (cores.snes9x)
  hotkeys.menu: …`). A system compares against the core level's notes, not the app's, so a core's note isn't repeated
  for a system that inherits it, and a system's own note that matches only an app-level one still shows.
  (2) The own-files guard is now checked first: `_scoped` reads its own files, then `_layered(look=not missing)` lists
  no core folder and reads no game file while they're missing. The listing moved from `_core_files` up to
  `_layered`; `_core_files` takes `listed` and the app-level list (deriving `below` and the app's notes).
  (3) and (4) are coverage tests that passed on the existing code: three names joined in the switched-off note, and
  an existing system file with no settings managed and its stale key rewritten to the core's value.
  RED for (1) and (2): 2 failed, 81 passed. GREEN: 109 passed (step and places tests); full suites 1205 passed,
  1 skipped on both Pythons.
- Ruled by the controller in this round: a folder key in a game file is never noted (the `below` decision above
  stands; Task 8 words writing.md accordingly).

## Open / blocked
- **`nintendo_pokemon_mini`: `PokeMini/pokemini.cfg` vs `PokeMini/PokeMini.cfg`.** Android's shared storage is
  case-insensitive (to confirm on the Nova), so the content-folder file and the core file are one file. With both
  `cores.pokemini.settings` and `systems.nintendo_pokemon_mini.settings` set and different, reap manages two
  instances of one file and they rewrite each other: `plan` never settles. Either alone is fine. Not built; for the
  controller's ruling. On `tasks/backlog.md`, "Waits on the user".
- **For Task 8 (docs):** `places.switched_off` is a new public function for architecture.md's `settings/places.py`
  row; writing.md's "ES-DE and RetroArch's cores" gains the notes this task makes (no facts for a core; switched off;
  a file in the core's folder that sets a managed key; one reap can't read; a core folder it can't list; "has no file
  per folder").
