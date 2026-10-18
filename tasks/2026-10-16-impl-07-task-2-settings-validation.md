# impl-07 Task 2: settings, `device` and the overrides, checked at every tier

## Status: Done
Started: 2026-10-17 00:22 CDT · Updated: 2026-10-17 00:29 CDT
The default scheme is in `defaults.yaml`; `device`, `settings` and the three overrides are checked at every tier
against `settings.json`, and the resolved config needs a value for every setting. 723 passed, 1 skipped on 3.13
and 3.11. Committed on `impl-07-settings`.

## Goal
The default scheme in `defaults.yaml`; validation of `device`, `settings` and `apps/cores/systems.<name>.settings`
at every tier against `settings.json`; on the resolved config, every setting has a value. `Builtin.settings`,
`load_builtin(data=)`, `validate_layer(..., settings=)`, `validate_resolved(..., settings=)`,
`load_user(..., settings=)` for Tasks 3-5. Brief: `.superpowers/sdd/impl-07-settings/task-2-brief.md`.

## Decisions
- **One leaf loop for both shapes:** `_check_settings` turns `device:` into one (path, group `device`, map) entry
  and `settings:` into one entry per valid group, then checks leaves once. `device`'s leaves are the settings
  whose group is `device`, which is exactly `Setting.device_wide`; no second helper was needed.
- **Hints are scoped as the dispatch says:** an unknown leaf under `device` is hinted among the two device-wide
  leaves only; under a group, among that group's leaves only; an unknown group among the non-device groups. So
  `settings: {device: …}` at the top level (not an override) is a plain unknown key with no hint.
- **`device` under an override is refused whatever its value** (map, scalar, empty): the refusal is about where it
  sits, so it doesn't also say "expected a map".
- **`validate_resolved` walks the path with `_has`:** a missing key or a non-map anywhere on it is "no value", so
  `settings: {hotkeys: x}` (which per-tier checks refuse anyway) can't crash it.
- **`_read(name, data)` keeps `importlib.resources` for the package** and uses `data / name` when given, so the
  shipped path is unchanged and `load_settings` gets `data / "settings.json"` or None.
- **configuration.md's Settings bullet also names `device:`** among what is checked against the settings list:
  the code now checks it there, and the bullet listed only `settings:` and the overrides.
- **No extra test for the `data=` seam:** Task 5's structural test is its user; a scratch probe exercised it here.

## Progress
- 2026-10-17 00:22 CDT: baseline `uv run pytest -q`: 715 passed, 1 skipped (B = 710 before Task 1's 5).
- ~2026-10-17 00:23 CDT: RED: the brief's 8 tests added verbatim; `uv run pytest tests/test_validate.py
  tests/test_resolve.py tests/test_builtin_data.py -q`: 8 failed, 43 passed ("top level: unknown key `device`" /
  "`settings`", "apps.ppsspp: unknown key `settings`", "profiles[0]: unknown key `settings`", "DID NOT RAISE",
  `KeyError: 'hotkeys'`, `KeyError: 'device'`).
- ~2026-10-17 00:25 CDT: GREEN: validate.py, builtin.py, user.py, resolve.py, common.py, defaults.yaml and the
  `BUILTIN` fixture; the three files 51 passed. configuration.md's Validation edited.
- ~2026-10-17 00:26 CDT: scratch probe (not committed) of 20 layer cases and the seam: top-level
  `settings.device`, `device: []`/`null`, a list group under a system, list/map/None/bool/int leaves, `device` as a
  scalar under an override, `device` plus an unknown group, `device` and an override inside a profile, hint scoping,
  non-text keys, a custom settings list; `validate_resolved` on `{}` and on a non-map group (14 problems each, no
  crash); `load_builtin(data=)` with a made-up `display.scale` (accepted with the custom list, refused with the
  shipped one, shown by `render`, and "gives no value for settings.display.scale" once its default is deleted).
  Every case a listed problem or a pass, no crash.
- 2026-10-17 00:28 CDT: full suite 723 passed, 1 skipped on 3.13.16 and on `--isolated --python 3.11` (3.11.17).
- 2026-10-17 00:29 CDT: self-review: the 129-character refusal line wrapped (the file's longest was 126); `_has`
  annotated `Any` with a docstring, since it walks into non-maps. Suites re-run, same counts.

## Open / blocked
- Nothing. Task 4 adds `apps=` beside `settings=` on `validate_layer` and `load_user`, and `apps` on `Builtin`.
