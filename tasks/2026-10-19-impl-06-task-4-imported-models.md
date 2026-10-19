# impl-06 Task 4: the four target models' controller facts, imported from the earlier probe; the probe's docs

## Status: Done
Started: 2026-10-19 12:37 CDT · Updated: 2026-10-19 13:42 CDT
Committed (f3d4c60), reviewed (the four files re-derived independently, every value matched), and fix round 1
(six docs items) committed (947b816) and re-reviewed clean; 875 passed, 1 skipped on 3.13 and 3.11.

## Goal
Task 4 of impl-06 (brief: `.superpowers/sdd/impl-06-model-probe/task-4-brief.md`): write
`src/reap/data/models/{rp-nova,rp5,thor,pocket-dmg}.json` with `save_controller` from the earlier project's
`retro-emulation-scripts/discovered/device_specs.yaml` (facts only), by a one-off script kept in the scratchpad and
never committed; add `test_every_target_model_profile_has_controller_facts` to `tests/test_builtin_data.py`; bring
spec.md's Status, devices.md, defaults.md, writing.md and architecture.md to the facts as built.

## Decisions
**The import script** is `scratchpad/task4/import_models.py` in the session scratchpad (session `60e5acfa`; not
committed, and gone when the scratchpad is), run from the worktree as
`uv run python <scratchpad>/task4/import_models.py <device_specs.yaml> src/reap/data`. Its printed record is
`task4/import-output.txt` beside it. What it does:
- maps each `device_specs:` entry to the built-in profile whose `match.model` is the entry's `model` (read from
  `profiles.yaml`), and stops unless each of the four model profiles gets exactly one entry;
- reads each entry's comment lines from the raw text (PyYAML drops them): the tagged `[xbox|retro] measured:` and
  `pressed:` lines give the faces per arrangement (every other item on a `measured:` line too), the `motion:` lines
  the axes witnessed, and the untagged `a=…` line the faces of a model with no tagged lines (the DMG);
- builds each slot by the brief's rules: the printed letter's keycode at the letter's position by `face_labels`;
  `l1 r1 l3 r3 start select` from `buttons`; `l2`/`r2` as `pad_axes`' axis, sign `+`, and on the DMG only also
  `buttons`' key; the d-pad as `pad_axes.hat`, up/left `-`, down/right `+`; the eight stick directions from
  `lstick`/`rstick` the same way; `pad` from `pad_identity`, per arrangement where it's a map;
- cross-checks, and stops on any disagreement: every slot a `measured:` line records equals the built slot (the
  Nova's 16 non-face slots in each arrangement); every `motion:` line's axes equal `pad_axes` for that arrangement
  (the RP5 and the Thor); the untagged face line equals the `button_layout_control.measured` arrangement's tagged
  line; `swaps` equals the pairs that exchange keycodes between the two face lines; `buttons` a/b/x/y,
  `buttons_settings` and `buttons_device` are the measured arrangement's;
- writes each file with `save_controller(controller_from(...))`.

Its four outputs are byte for byte the pre-flight's scratch outputs (`scratchpad/preflight/src/reap/data/models/`;
`diff` of each: none), which a different script wrote without the cross-checks.

**Values taken as conventions, not from the file** (the brief's):
- `probed.fingerprint` `"imported"`; `probed.android` `13` (devices.md's Recorded properties, read 2026-10-12, not
  the YAML); `probed.date` `"2026-09-19"` (the YAML dates the Thor's and the DMG's notes 2026-09-19; the Nova's and
  the RP5's entries carry no date);
- the DMG's one arrangement is named `xbox`;
- signs: triggers `+`, up/left `-`, down/right `+`, wherever no `measured:` line records them: the RP5's and the
  Thor's d-pad, sticks and triggers; the Nova's four stick directions up and left (its lines record only right
  and down); all of the DMG's (its notes, read but not parsed, agree for the hat, which went -1/+1 for up/down
  and left/right, and the triggers, which drive to full scale; for the sticks they say only "both extremes");
- the trigger key on the DMG only: its `buttons:` comment says each press sends `BTN_TL2`/`BTN_TR2` and drives the
  axis. The Nova's, the RP5's and the Thor's `l2: 104`/`r2: 105` are the key layout's answer, not a press, so not
  imported.

## Progress
- 2026-10-19 12:38 CDT: `test_every_target_model_profile_has_controller_facts` added to `tests/test_builtin_data.py`
  (the brief's text). RED: `uv run pytest -q tests/test_builtin_data.py` -> 1 failed, `assert set() ==
  {'pocket-dmg'...'rp5', 'thor'}`, as expected.
- 2026-10-19 12:40 CDT: import script written and run; the first run stopped on my own check that `pad_axes` is per
  arrangement exactly when there's a switch (the Nova has a switch and flat axes, as the brief says), narrowed to "no
  per-arrangement axes without a switch". Four files written. GREEN: `tests/test_builtin_data.py` 19 passed; `uv run
  pytest -q` -> 875 passed, 1 skipped.
- 2026-10-19 12:46 CDT: docs. spec.md Status (the model probe built; the four models' facts imported, the Nova's to
  be probed by reap; `reap-scan models` off the not-built list). devices.md: Controllers (stored in `data/models/`;
  imported, with what `probed` says and the sign convention; probed by reap: none; the `var/probes/` record; the
  DMG row's pad moved to the Xbox column with "stored as `xbox`"; the Nova's triggers 23/22 in both arrangements,
  since its `[retro] measured:` line says so; a trigger-keycodes bullet), and "To support another model" step 4
  (`accept` writes the file; a `controller:` in `profiles.yaml` beside it is refused). defaults.md: line 7 and
  Model profiles (the file, attached at load, a link to scanning.md's "The facts", the two refusals). writing.md:
  `controller.switch` and `controller.arrangements[mode].slots`. architecture.md: the layer row, the `reap.data`
  line, the `appdata.py` row, the `config/builtin.py` row, a `data/models/<profile>.json` row, the revision-2
  `reap.appdata` row. Beyond the list: configuration.md's `profiles[].controller` row ("the keycode for each
  position" -> what each slot sends, with links), and the stale comment in the Thor profile test.
- 2026-10-19 12:47 CDT: self-review read of every changed doc section and the four files against the YAML. Fixed:
  architecture's `reap.appdata` writes cell named `probe` as a `save_controller` caller (it writes `facts.json`
  through `dump_controller` in `scan/models.py`); devices.md's "imported on 2026-09-19" narrowed to what the file
  dates (the Thor's and the DMG's reads); "no press showed" the Nova's trigger keys narrowed to "no recorded press".
  `uv build --wheel` into the scratchpad lists the four `reap/data/models/*.json`.
- 2026-10-19 12:49 CDT: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` -> 875 passed, 1 skipped
  each (874 + 1). Committed with the brief's subject line, files by name.
- 2026-10-19 13:00 CDT: fix round 1, six items from the review, all docs plus one comment. (1) Back buttons: M1/M2
  aren't slots, so no controller facts name them, in devices.md, configuration.md:145 and the comment at
  `config/validate.py:314` ("one model's pad, or one unit's"). (2) The slot schema restated in defaults.md's Model
  profiles and writing.md's Controller binds replaced by the link to scanning.md's "The facts". (3) writing.md's
  one-arrangement bullet says the probe names it `xbox` and a value that doesn't match the model's one arrangement
  gets a note (the schema accepts a lone `retro`). (4) devices.md step 4 split: for a built-in profile `accept`
  writes the file and no `controller:` goes into `profiles.yaml` by hand (step 2's built-in profile is still a hand
  edit there); for a `config.yaml` profile, copy the session's `facts.json` less `format` and `profile` into its
  `controller:` (`tests/test_validate.py:322` and `:339` cover that form). (5) The Imported bullet says where
  `probed.android` 13 comes from (check 1, 2026-10-12). (6) "the workspace isn't committed" -> "`var/` is never
  committed". `uv run pytest -q tests/test_docs_terms.py tests/test_builtin_data.py tests/test_validate.py` -> 58
  passed; `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` -> 875 passed, 1 skipped each.
- 2026-10-19 13:42 CDT: fix round 1 re-reviewed clean (Opus 5.5; recorded in the SDD ledger,
  `.superpowers/sdd/impl-06-model-probe/progress.md`); task complete.

## Open / blocked
- The imported facts' unrecorded signs are a convention until a reap probe; the Nova probe checks one model.
