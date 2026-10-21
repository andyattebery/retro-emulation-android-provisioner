# impl-08, the settings step: handoff for a fresh session

## Status: Done
Started: 2026-10-20 20:43 CDT · Updated: 2026-10-20 20:52 CDT
Written by the session that finished phase 3's five mappings, impl-06 and its Nova step; nothing of impl-08 exists yet.

## Goal
impl-08 of `plans/2026-10-13-app-configuration.md` (phase 5.1): the settings step, `reap plan`/`apply` writing the
settings the five mapped apps can take. The user took impl-06 ahead of the other scanners on 2026-10-19 so that
impl-08 could follow; the gate for these five apps is already answerable (13 `file` routes, 11 `by_hand`, 0 `import`,
0 `automation`), so impl-08 builds the file and by-hand routes and the controller mode, not imports or automation.

## What to do, in order

1. **A design view first** (memory `plan-review-design-view`): pieces, the step's flow on one device, the schema of
   anything new (`state.json`'s records for by-hand settings, the originals folder), the decisions for the user with
   recommendations, enforced-vs-convention. Hand it over and stop; the user answers ("your recommendations are fine"
   is the usual form). Then `superpowers:writing-plans` into `plans/<date>-impl-08-settings-step.md` with a "Running
   this plan" section like impl-06's, and the user chooses the execution method (subagent-driven on a branch is what
   impl-02..07 did; every subagent on Opus 5.5, memory `subagent-models`).
2. **Don't re-ask what's settled.** The user has pushed back twice on questions already answered by the docs or the
   plan ("i thought it was defined already"). Feature 14 in `docs/spec.md`, `docs/topics/writing.md` (the whole doc
   is the step's contract) and the plan's Feature 3 section decide most of it. The design view fills in only what
   they leave to implementation.

## Read first
- `docs/spec.md` (Terms, 12–14, Status); `docs/topics/writing.md` whole; `docs/topics/settings.md` (Hotkeys, Controls,
  Folders); `docs/topics/scanning.md` ("`<app>.yaml`: the mapping", Places, "The model probe" for the facts' shape);
  `docs/topics/install.md` (storage access, the grants step, state and cache); `docs/architecture.md` (layers: a
  `reap.settings` package at layer 5, after `reap.cores`; "Where revision 2 plugs in"; Steps).
- Code: `src/reap/appdata.py` (`Route`, `Binds`, `ByHand`, `Mapping.unbound`, `Controller`/`Arrangement`/`Signal`,
  `Apps`, `find_key`); `src/reap/config/settings.py` (`effective()`); `src/reap/run.py` and `src/reap/pipeline.py`
  (the step contract and order); `src/reap/cores/step.py` and `src/reap/install/step.py` as the step pattern;
  `src/reap/device/adb.py` (`shell`, `push`, `pull`, `stream`); `src/reap/state.py`.
- Data: the five mappings in `src/reap/data/apps/*.yaml` (RetroArch: 7 file routes + binds + `unbound: nul`; PPSSPP:
  5 file routes in `controls.ini` with the `ppsspp_binding` encoder, binds, `unbound: ""`; ES-DE: one file route,
  `InputSwapButtons`; melonDS and WatermelonDS: by_hand routes; DuckStation and NetherSX2: the `by_hand` block);
  `src/reap/data/models/*.json` (the controller facts; the Nova's triggers probed 2026-10-20 send key and axis).
- The run records with the decisions behind the mappings: `tasks/2026-10-18-phase-3-*-routes.md` and
  `plans/2026-10-18-phase-3-*-design.md`, `tasks/2026-10-20-by-hand-without-a-scan.md`.

## What exists that impl-08 consumes
- `effective(values, app=, core=, system=)` gives each setting's value for an app with where it came from.
- `Apps().mapping(app)` gives the checked mapping; `.stored(app)` the stored scan (places with `at`/`moved_by`).
- The profile's `controller:` block (from `data/models/`): `switch` (table, key, values) for the controller mode;
  `arrangements[mode].slots[slot]` → `{key, axis, sign}` for the `keycode` encoder and binds.
- `ENCODERS = ("text", "keycode", "device_name", "ppsspp_binding")`: names only; impl-08 gives each code and adds
  the test that every name has a handler (backlog).
- Format handlers to write: `retroarch_cfg`, `ini` (PPSSPP), `es_settings_xml` (ES-DE); the others wait for their apps.

## Decisions the backlog holds for impl-08 (tasks/backlog.md, "Waits on a named plan")
- PPSSPP drops a `controls.ini` name with no mapping on save: an absent key compares equal to `unbound: ""`.
- A string raw value may hold a newline: refuse or escape on line formats.
- `effective()` returns an enum as written: look a route's `values` up by `appdata.text(value)`.
- `render(secret=)` defaults to no mask; consider requiring it when `plan` gains secret handling.
- Several folder grants with no marker (melonDS's `roms`/`saves`/`bios_ds`) can't be told apart; what `plan` says.
- WatermelonDS rc3 keeps several DSi profiles against one `bios_dsi` place; how a `string_set` raw value is written.
- A one-arrangement model with `device.controller_mode` set to the other value gets a note; which slots its binds use.
- **Blocking for ES-DE, "Waits on the user":** `esde` isn't in `defaults.yaml`'s `apps`, so `apps.esde.settings`,
  `.raw` and `.data_folder` fail "needs a `pack_id`"; an extra APK with settings needs a way into the catalog before
  impl-08 can write ES-DE's `InputSwapButtons`. Raise it in the design view's decisions.

## Devices
The Nova (`6624e18`, Android 13) is at hand and has reap's controller facts. Device steps follow memory
`device-steps-wait-for-ready`: connected means read-only; anything watched or tapped waits for the user's "ready".
A probe or capture the user considers a one-off by hand is unwelcome ("the solution here isn't you doing this
ad-hoc"): build the tool's option instead.

## Baseline
`main` at `5c95258`; 894 passed, 1 skipped on 3.13 and on `uv run --isolated --python 3.11` (memory
`reap-test-commands`). Git writes need the user's quoted authorization (the user's CLAUDE.md).

## Decisions

## Progress
- 2026-10-20 20:43 CDT — handoff written; the user chose a fresh session for impl-08 (this one is out of context).
- 2026-10-20 20:52 CDT — picked up by the fresh session; the run's record is `tasks/2026-10-20-impl-08-settings-step.md`.

## Open / blocked
- Nothing here: see `tasks/2026-10-20-impl-08-settings-step.md`.
