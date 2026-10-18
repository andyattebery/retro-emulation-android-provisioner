# impl-07 Task 3: the mapping's schema and `check_mapping`

## Status: Done
Started: 2026-10-17 00:40 CDT · Updated: 2026-10-17 01:04 CDT
The mapping's schema, `check_mapping` and `Apps` are in `reap.appdata`; scanning.md's mapping section is the field
table; review fix round 1 closed the import and automation routes. 741 passed, 1 skipped on 3.13 and 3.11
(B 723 + 18). Committed on `impl-07-settings`.

## Goal
The mapping's schema in `reap.appdata`: `Route` (four routes), `FirstRun`, `Chords`, `Binds` with `DeviceKey`,
`Refusal`, `Mapping` carrying them; `load_mapping` parses each block; `find_key`, `own_files`, `raw_files`,
`data_folder_moves`; `check_mapping` against the stored scan and the settings list; `Apps`, the memoised lookup.
`docs/topics/scanning.md` "`<app>.yaml`: the mapping" becomes the field table. Brief:
`.superpowers/sdd/impl-07-settings/task-3-brief.md`.

## Case set (measured on the shipped data, 2026-10-17 00:40 CDT)
- 5 stored scans, 5 mappings (each `reviewed` + `settings: {}`, no route).
- own-keys file places: RetroArch 2 (`retroarch.cfg`, `core_remap` scope core), ES-DE 2 (`es_settings.xml`,
  `gamelist.xml` scope system), PPSSPP 2, melonDS 2, WatermelonDS 4; unscoped (raw files): 1, 1, 2, 2, 4.
- data place movers: RetroArch launcher ×2 (can't move), ES-DE picker, PPSSPP picker + first_run; melonDS and
  WatermelonDS no data place. So `data_folder_moves`: F, T, T, F, F.
- list keys: PPSSPP 3 (`Path{n}`, `PostShader{n}`, `FileName{n}`), none elsewhere.

## Decisions
- **The dispatch's resolutions, as given:** `Apps(settings=None)` loads the shipped list on first use (a
  property); a mapping failing `check_mapping` isn't memoised; a `binds.file` that isn't an own-keys file is
  "binds: <file> isn't a file place with its own keys" and its slots aren't looked up; one `values` rule for every
  route (a button's `values` on a file route is a subset check, `missing` only for an enum's file route).
- **Routes are built with `Route(**fields)`**, so an unknown field is the dataclass's TypeError, which the loader
  turns into `path: settings.<name>: …` as the brief says. `first_run`, `chords`, `binds` and `binds.device`
  likewise. Only `data_folder` and each refusal are checked by hand (the brief's refusal message; `refuse` the
  one field).
- **Unknown top-level keys are refused** (`unknown key `chord` (did you mean `chords`?)`), one extra test. Why:
  every block is closed, so a misspelt block name was the one way left to fail open; `chord:` would read as an
  app with no chords. All five shipped mappings and `save_reviewed`'s new mapping hold only known blocks.
- **Text checks in the dataclasses:** `file`, `where`, `start`, `intent`, `check`, `checked_on`, a refusal's
  `named` and `why`, and each action, must be text; `values` entries must be scalars (no null, no list), passed
  through `text`. The design's table says "text" for these; without the check a YAML number or null would
  reach the settings step.
- **`binds.device` errors say `binds: device: …`,** and a bad slot key `binds: south: …`, so the block is clear.
- **`data_folder_moves` reads `purpose == "data"`,** not the place's name: purpose is what the schema defines.
- **`find_key` prefers the exact key path,** then the first list key whose `{n}` parts match `[0-9]+` (ASCII, not
  `\d`) and whose other parts are equal; a non-text part matches nothing.
- **Every route is closed (review fix round 1):** `import` takes only `file`, `start`, `intent` and `values`;
  `automation` only `actions`, `check` and `values`. Why: before, a `key` written on either escaped both
  `check_mapping` (which looks only at file routes) and the scan's Broken check (`uses()` skips them), and the
  docs and docstring already claimed every block closed.
- **`_hint` is duplicated** from `validate.py` (three lines): `reap.appdata` can't import `reap.config`.
- **`Reviewed` is unchanged** although the brief lists it under Modify: nothing in the task needs it changed, and
  its signature must stay.
- **scanning.md:** "phase 3" and "the gate" kept as the brief words them; the gate is explained in one bullet.
  The example uses RetroArch's key names, all checked present in `retroarch.scan.json`, labelled illustration.
  "Each records the version it was checked on" was narrowed to `first_run` and `chords` (refusals and binds
  have no `checked_on`).

## Progress
- 2026-10-17 00:40 CDT: baseline `uv run pytest -q`: 723 passed, 1 skipped (B 710 + Tasks 1–2's 13).
- 2026-10-17 00:41 CDT: RED: the brief's tests added verbatim to `tests/test_appdata.py` (plus `SETTINGS`, the
  `input_save_state_btn` key, `encoder: text` in `test_uses_lists_file_routes_only`, the shipped-data
  extension); `uv run pytest tests/test_appdata.py tests/test_scan_cli.py -q`: 1 collection error,
  `ImportError: cannot import name 'Apps' from 'reap.appdata'`.
- ~2026-10-17 00:44 CDT: implemented; the same run: 4 failed, 80 passed, the four named in the brief
  (`a file route needs file, key and encoder`). `encoder: keycode` added to those four lines only: 84 passed.
- 2026-10-17 00:45 CDT: extra test `test_a_mapping_holds_only_its_blocks`: fails with the check disabled, passes
  with it; 85 passed.
- ~2026-10-17 00:47 CDT: scratch probe (not committed) of 30 load shapes, 11 check cases, 9 `find_key` paths and
  `Apps` memoisation: all as intended; one message reworded (`data_folder: takes only refuse, …`).
- ~2026-10-17 00:49 CDT: scanning.md's mapping section rewritten; self-review of the diff, three doc wordings and
  one code restructure (`values` branch without `continue`).
- 2026-10-17 00:51 CDT: `uv run pytest -q`: 739 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q`:
  739 passed, 1 skipped. `git diff --stat -- src/reap/scan src/reap/data`: empty. Committed `7c5722e`.
- ~2026-10-17 01:02 CDT: review fix round 1 (Important: import/automation took any field). RED: two
  parametrised cases added; `uv run pytest tests/test_appdata.py -q`: 2 failed, 68 passed. GREEN after the two
  "takes only" rules: 70 passed; the reviewer's two probes now refuse, and allowed shapes still load.
- 2026-10-17 01:04 CDT: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`: 741 passed, 1
  skipped on both.

## Open / blocked
- None for this task. For Task 4: `check_mapping` runs through `Apps.mapping`, so the shipped PPSSPP refusal
  is accepted (its data place moves by picker); `raw_files` excludes `core_remap` and `gamelist.xml`.
