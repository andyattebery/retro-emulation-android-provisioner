# impl-09 Task 4: ES-DE's per-system emulator

## Status: Done
Started: 2026-11-09 00:11 CST · Updated: 2026-11-09 00:21 CST
The emulator block, its checks, the value rule and the step's first scoped source are built; 1156 passed, 1 skipped
on 3.13 and 3.11. Committed on `impl-09-scoped-files`. Docs are Task 8's.

## Goal
ES-DE's emulator for each enabled system reaches `gamelists/<system>/gamelist.xml`: the mapping's `emulator` block
(`Emulator`, `check_mapping`'s rules, `uses`), the general value rule (`wanted.frontend_changes`), and the step's
first scoped source (`step._scoped`, called in `_work` after `_moves`, before `_files`). Brief:
`.superpowers/sdd/impl-09-scoped-files/task-4-brief.md`.

## Decisions
- **Case set** (`uv run python` over `load_builtin()`, the shipped scans, mappings and `folders.json`):
  - 7 shipped mappings; 2 by_hand (duckstation, nethersx2). No route or `binds.file` names a scoped file (the new
    check_mapping rule refuses nothing shipped). Own-keys scoped files: ES-DE `gamelist.xml` (system), RetroArch
    `core_remap` (core). Only ES-DE's scan lists systems (195; 12 with no commands, none of them one of reap's 49).
  - 49 reap systems, 49 folders, every ES-DE system name equals its folder, no two share one.
  - The rule over the defaults: 33 RetroArch systems resolve by core (one each; `nintendo_64` through the build id
    `mupen64plus_next_gles3`); 16 standalone: 12 have one command whose first package is the app's, `nintendo_ds` 2
    launching narrowed to 1 by the first package, `ps2` and `psp` 1 launching with another package first, `ps3` 3
    launching with none first: the one note. 14 differ from ES-DE's default command.
- **The own-files guard holds back only when there is a scoped change to hold back.** Read literally, the brief's
  rule ("returns nothing, with one note, when any own-keys file the mapping writes has no Document yet") would put
  "its per-system files follow on a later run" on every app whose own file is missing, RetroArch included, which has
  no per-system source in this task, and on an ES-DE with no system enabled. So `_scoped` builds its changes first and
  returns the one note only when one of them is a `KeyChange`; the notes that come without one ("no folder known",
  "no command of … launches") pass through. Task 7's branches append to the same `got`, so the guard covers them.
- **"Whose commands carry a core" is read off the matching commands**, not off the system's `core` or the app's name:
  `_launching` takes the commands whose `packages` hold the app's package; if any of those carries a `core`, it keeps
  the ones on `core` or a build id; else the ones whose first package is the app's, falling back to all. Over the case
  set the two branches never mix (every RetroArch command carries a core; no standalone one does).
- **`packages` is typed `dict[str, str | None]`**, not the brief's `dict[str, str]`: an app with only a `source` has
  neither `package` nor `pack_id`, and `packages.get(app)` of None matches no command (a note), which is what it
  should do.
- **`_frontend` is a private helper of `_scoped`** that turns `run.values` and the folder table into
  `frontend_changes`' inputs, so `_scoped` stays a list of branches for Task 7 to add to. `_scoped`'s `arrangement`
  and `storage` are unused here (the ruled signature; Task 7's `app_wanted` calls take them).
- **The route rule** (`<here>: <file> is a per-<scope> file; a route names an unscoped file`) sits between the
  own-keys check and the key check for both a file route and `binds`, so a scoped file's keys aren't then looked up.

## Progress
- 2026-11-09 00:13 CST: tests written (appdata 5 + 2 malformed-block rows, wanted 3, step 5). RED: appdata and wanted
  fail to import `Emulator`/`frontend_changes`; step 4 failed, 2 passed (the default-emulator test is a negative one
  and passes before the change; the existing extra-APK test).
- 2026-11-09 00:19 CST: implemented `Emulator`, the block, the checks and `uses` (appdata), `frontend_changes` and
  `_launching` (wanted), `_scoped` and `_frontend` (step), the block in `esde.yaml`. The three files pass; a probe of
  the plan and apply showed the two set lines, the created skeleton, one close, a quiet second plan, and for a fresh
  ES-DE only `es_settings.xml`'s line and the note.
- 2026-11-09 00:21 CST: both suites 1156 passed, 1 skipped (3.13 and 3.11). Committed.

## Open / blocked
- For Task 8 (docs), beyond what its brief names: scanning.md's mapping table also gets the new route rule (a route
  or `binds` names an unscoped file); writing.md "Files that don't exist yet" gets the scoped file's wait (no scoped
  file while the app's own files aren't there, with its note).
