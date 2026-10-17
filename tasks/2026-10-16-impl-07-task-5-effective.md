# impl-07 Task 5: `effective()`, the made-up-setting structural test, and the docs that describe the whole

## Status: Done
Started: 2026-10-17 01:30 CDT · Updated: 2026-10-17 01:39 CDT
`effective()` is in `reap.config.settings`; the made-up-setting structural test passes; settings.md, architecture.md's
Modules table and spec.md's Status describe the whole. 754 passed, 1 skipped on 3.13 and 3.11 (751 + 3, as the
brief expects). Committed on `impl-07-settings`.

## Goal
`reap.config.settings.effective(values, settings, *, app=, core=, system=)`: for every setting that isn't
device-wide, `(value, where)` from the most specific of `systems.<system>.settings`, `cores.<core>.settings`,
`apps.<app>.settings`, `settings`; a setting with no value anywhere left out. `tests/test_adding_a_setting.py`, the
structural check settings.md promises. Docs: settings.md "Adding a setting", architecture.md's `appdata.py` row and
a new `config/settings.py` row, spec.md's Status paragraph. Brief:
`.superpowers/sdd/impl-07-settings/task-5-brief.md`.

## Case set (measured on the shipped data, 2026-10-17 01:30 CDT)
- settings.json: 14 settings; 2 device-wide (`device.controller_mode`, `device.storage`), 12 that `effective`
  covers (7 `hotkeys.*`, `controls.layout`, 4 `folders.*`).
- defaults.yaml: `device` and `settings` hold every setting; 20 apps, 49 systems, 24 cores, none with a
  `settings` override. profiles.yaml: 4 profiles, none with `settings`.
- sources `effective` reads, most specific first: `systems.<system>.settings`, `cores.<core>.settings`,
  `apps.<app>.settings`, `settings`. Any of app, core, system may be None (that source is skipped).

## Decisions
- **A `None` value counts as no value** (`group.get(leaf)`, as the brief words Step 3), so `effective` falls through
  to the next source. Why: validation refuses `null` for every setting type at every tier, so a resolved config
  never holds one; treating it as absent keeps the function total on unvalidated input instead of returning
  `(None, where)`.
- **`settings` is a parameter, not read inside** (the brief's signature): the caller passes `builtin.settings`, so a
  test's settings list (the made-up `display.scale`) flows through without the module loading the shipped one.
- **architecture.md's `appdata.py` row names the mapping's classes in full** (`Route`, `Binds`, `DeviceKey`,
  `FirstRun`, `Chords`, `Refusal`, `check_mapping`) where the brief wrote "`Route`, `Binds`, …, `check_mapping`".
  Why: the row is a reference; a literal "…" would send a reader to grep for the rest.
- **The new `config/settings.py` row sits between `config/resolve.py` and `config/show.py`:** the order a run takes
  (resolve, then the settings' values, then show). The layer table and the unit table's `reap.appdata` row are
  untouched; `tests/test_architecture.py` passes without edits.
- **settings.md quotes "planned and written"** as the brief does, so the sentence reads as naming the two checks.

## Progress
- ~2026-10-17 01:31 CDT RED: `uv run pytest tests/test_resolve.py tests/test_adding_a_setting.py -q` -> 2 collection
  errors, `cannot import name 'effective' from 'reap.config.settings'`.
- 2026-10-17 01:32 CDT GREEN: `effective` in `src/reap/config/settings.py`; the same command -> 14 passed. The two
  structural tests needed no code beyond `effective`: Tasks 1-4 already validate, resolve and show a setting that
  exists only in test data.
- ~2026-10-17 01:36 CDT Docs: settings.md "Adding a setting" last paragraph; architecture.md `appdata.py` row and the
  new `config/settings.py` row; spec.md Status (feature 12's declaring half built; "The settings step (feature 14),
  the rest of 13 …"; Updated 2026-10-17 from `date +%F`).
- ~2026-10-17 01:38 CDT `uv run pytest -q` -> 754 passed, 1 skipped; `uv run --isolated --python 3.11 pytest -q` ->
  754 passed, 1 skipped; `tests/test_docs_terms.py tests/test_architecture.py` -> 4 passed. Both new tests diffed
  against the brief's code blocks: identical.

## Open / blocked
- For impl-08: `effective` returns the value as merged, so an enum given as a YAML number (`scale: 2`, accepted
  because enums compare as text) comes back as `2`, not `"2"`. The settings step should look a route's `values` up
  by `appdata.text(value)`.
