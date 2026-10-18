# impl-07 Task 1: the settings list as shipped data

## Status: Done
Started: 2026-10-17 00:08 CDT · Updated: 2026-10-17 00:13 CDT
The settings list, `Setting`, `load_settings`, `text` and the six vocabularies are in `reap.appdata`; 715 passed,
1 skipped on 3.13 and 3.11. Committed on `impl-07-settings`.

## Goal
`src/reap/data/settings.json` (the 14 settings), `Setting`, `load_settings`, `text` and the closed vocabularies
(`BUTTONS`, `SLOTS`, `SETTING_TYPES`, `ROUTES`, `ENCODERS`, `FIRST_RUN`) in `reap.appdata`; the docs renamed from
`settings.yaml` to `settings.json`, and "How a setting is defined" given the file's format and the four value
types. Brief: `.superpowers/sdd/impl-07-settings/task-1-brief.md`. The default scheme in `defaults.yaml` is Task 2's.

## Decisions
- **An enum compares `text(value)`, and only for a scalar** (str, int, float, bool): the dispatch's resolution
  makes `check(2)` fit `["1", "2"]`; gating on scalars keeps `None`, a list or a map from matching by its `str()`.
- **`load_settings` catches `OSError`, `UnicodeDecodeError` and `json.JSONDecodeError` as "not readable JSON"
  before the hook's `ValueError`:** the last two are `ValueError` subclasses, so caught later they would read as
  a bare duplicate message.
- **Shape checks beyond the brief's tests, all inside "anything but `name: {type, values?}`":** an entry that
  isn't a map or has no `type`; a key other than `type` and `values` (named, so a `default` put there by mistake
  says so); `values` that isn't a non-empty list of scalars (a string would otherwise become a tuple of letters).
- **A duplicate inside an entry** (`{"type": …, "type": …}`) says "`type` is listed twice" without the setting's
  name: the brief's form, `ConfigError(f"{path}: {exc}")`, for a repeat at any level.
- **The docs' four-row table has `type | a value is | used by`:** the design view's "checked" column folded into
  "a value is", so `device.storage` can sit on the last row as the brief asks.
- **Test layout:** the brief's five tests, appended with two blank lines between them as the file has.

## Progress
- 2026-10-17 00:08 CDT: baseline `uv run pytest -q`: 710 passed, 1 skipped. Case set for the rename: 6 doc lines
  name `settings.yaml` (spec.md 37; architecture.md 183, 186, 210; settings.md 221, 239), as the brief says.
- ~2026-10-17 00:09 CDT: RED: the five tests added; `uv run pytest tests/test_appdata.py -q` is one collection
  error (`cannot import name 'BUTTONS'`, the first missing name in the import list).
- ~2026-10-17 00:10 CDT: `settings.json` written; `cmp` with the design view's block: identical.
- ~2026-10-17 00:11 CDT: GREEN: `tests/test_appdata.py` 52 passed. A probe of 14 bad files and odd values
  (nested repeat, values as a string, empty values, extra key, three-part name, not UTF-8, missing file; `True`,
  `None`, a list, a map against each type) gave a ConfigError or a problem for each, no crash.
- ~2026-10-17 00:12 CDT: docs renamed (6 lines; `grep` leaves no `settings.yaml` in `docs/`); "How a setting is
  defined" rewritten. Full suite 715 passed, 1 skipped on 3.13 and on `--isolated --python 3.11`.
- 2026-10-17 00:13 CDT: self-review: two docstrings tightened (`device_wide` said "takes no override", which a
  profile's `device.storage` contradicts; the module docstring claimed refusal for mapping vocabularies Task 3
  wires). Suites re-run, same counts.

## Open / blocked
- `SLOTS`, `ROUTES`, `ENCODERS` and `FIRST_RUN` have no user in this commit; Task 3's mapping schema uses them.
