# pack-single-file: the variant goes; WatermelonDS is the default DS emulator

## Status: Done
Started: 2026-10-15 21:27 CDT · Updated: 2026-10-15 21:38 CDT
One commit on `pack-single-file` (from `main` at `8d27b49`); 611 passed, 1 skipped on 3.13 and 3.11. Not merged.

## Goal

One commit on branch `pack-single-file`: reap takes the pack's one asset `obtainium-emulation-pack-<tag>.json`
(the pack's `v8.0.0` and `v8.0.1` ship only that), `pack.variant` stops being a config key (a config that still
sets it fails with a message naming `v8.0.0`), state and the Obtainium step drop the variant (an older
`state.json` with it still loads), and WatermelonDS becomes the default DS emulator for every model, with the
Thor profile keeping only its `match`. Docs first. The brief is the coordinating session's task file,
`tasks/2026-10-15-pack-single-file.md`.

## Decisions

- **The brief's seven decisions are the user's** ("fix this"; "WatermelonDS should be the default but both apps
  should be supported"), carried out as written unless noted here.
- **The gone key is checked before the unknown-key check,** through a `GONE_KEYS` map beside `MOVED_KEYS` in
  `config/validate.py`, so `pack.variant` (top level or in a profile) gets "the pack has shipped one file since
  v8.0.0; remove this key" and never "unknown key". Built-in data goes through the same check.
- **An old `state.json`'s `variant` is dropped at load,** from `pack` and `obtainium_import`, so no step sees it
  and the next write leaves it out. A run with nothing to apply doesn't write the file, so the key can stay on
  disk until reap next writes; the Obtainium step no longer reads it either way.
- **The cache file is `<cache>/<tag>/pack.json`.** Files from before (`<tag>/standard.json`,
  `<tag>/dual-screen.json`) are no longer read; a tag cached only under the old name is fetched once more.
- **WatermelonDS's open-check-8 note moved** from defaults.md's model-profile section to its Systems notes (a
  new "DS" bullet), since the default is no longer the Thor profile's.
- **`test_resolve.py`'s fixture now mirrors the real data** (Thor profile with only a `match`, DS default
  `watermelonds`) so its worked-example test follows configuration.md's rewritten example; the "top level beats
  the model profile" test builds its own profile that sets the DS emulator.

## Progress

- 2026-10-15 21:30 CDT: read CLAUDE.md, spec.md, architecture.md and the topic docs; grepped `variant|dual`
  over `src/`, `tests/` and `docs/`. Beyond the brief's list, the variant also appears in
  `install/wanted.py:54` (a missing-entry message), `commands/pack.py` (help and output), docs `cli.md:19`
  and `install.md:38,250,262,267`, and tests `test_validate`, `test_config_show`, `test_apps_plan`,
  `test_wanted`, `test_plan_apply_commands`, `test_pack_model`, `test_obtainium_link`. All go in this change.

- 2026-10-15 21:35 CDT: docs first: spec.md features 5 and 8; pack.md "Releases" and the history section
  "Two files, then one" (replacing "Variants"); configuration.md (consequence paragraph made generic, the
  gone-key sentence under Validation, allowed values, `config show` example, key-reference row, worked example);
  defaults.md (DS default, the new DS note with open check 8, the Wii U note, the apps table, the Thor row);
  devices.md's Thor row; obtainium.md (what is sent, the size line, the table row, the record); install.md
  (resolution sharing, the cache tree, state contents, the old-state sentence); cli.md's `reap pack` row;
  architecture.md's `pack/fetch.py` row.
- 2026-10-15 21:35 CDT: tests written and run red: 62 failed, 549 passed, 1 skipped (signature changes plus
  the new tests: one-file release, pre-v8 pinned tag, `pack.variant` message, old state file, Thor profile,
  DS default, `config show` without `pack.variant`, the plan header).
- 2026-10-15 21:36 CDT: code changed (fetch, model, state, Obtainium step, pipeline, pack command, wanted,
  validate, defaults.yaml, profiles.yaml). Suite green: 611 passed, 1 skipped on 3.13 and on
  `uv run --isolated --python 3.11`. The live test lost its variant parameter, so 2 skipped became 1.
- 2026-10-15 21:38 CDT: review read of the whole diff. Fixed: pack.md claimed every release before `v8.0.0`
  had two files (only `v7.19.0` is known), now "older releases such as `v7.19.0`" and "up to `v7.19.0`, the
  pack shipped two files"; `test_pipeline` read the record through `DeviceState.load`, which now drops a
  variant and so would hide one written by mistake, now it reads the raw file. Suite again 611 passed,
  1 skipped on both Pythons. Leftover grep: `variant` remains only in the gone-key message, the state
  loader that drops it, the history section and the tests that cover them; `dual` only in the history,
  the Cemu notes and the historical check results in devices.md (left as run).

## Open / blocked

- **Not checked against the live pack (no network in this task):** defaults.md's apps table names `cemu`'s
  pack entry "Cemu" and says every pack id comes from v7.19.0; v8's entry may be named "Cemu (DS)", and only
  MelonDS and WatermelonDS are known (from the melonDS research) to keep their ids in `v8.0.1`.
  `REAP_LIVE=1 uv run pytest tests/test_live.py` checks every catalog id against the latest release.
- The melonDS research's finding that WatermelonDS is a separate repository (scanning.md's WatermelonDS row)
  is outside this change; that row is unchanged.
