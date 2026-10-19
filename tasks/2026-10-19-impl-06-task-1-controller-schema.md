# impl-06 Task 1: the controller facts' schema, data/models/<profile>.json, attached to the profile

## Status: Done
Started: 2026-10-19 10:52 CDT · Updated: 2026-10-19 13:42 CDT
Task commit 7dc461e and fix round 1's 5cb4e29; 828 passed, 1 skipped on 3.13 and 3.11. The fix round was
re-reviewed clean.

## Goal
Task 1 of impl-06 (brief: `.superpowers/sdd/impl-06-model-probe/task-1-brief.md`): the controller
facts' closed schema in `reap.appdata` (`Signal`, `Pad`, `Switch`, `Probed`, `Arrangement`,
`Controller`; `controller_from`, `controller_json`, `dump_controller`, `load_controller`,
`save_controller`), `data/models/<profile>.json` attached to the built-in profile by `load_builtin`,
`controller` validated in `_check_profiles` on every tier, atomic in the merge, one `config show` row.

## Decisions
Carried by the brief (not re-decided): the data's `profile` wins over the argument; `controller_json`
is the in-profile form (no `format`/`profile`); missing slots listed in `SLOTS` order; `controller`
handled in `_check_profiles` only, `PROFILE_TOP_KEYS` unchanged; atomic merge; one show row.

Made here, within the brief:
- **`load_controller` calls `controller_from(data)` with no `profile` fallback.** A models file and a session's
  `facts.json` both carry `profile` (`dump_controller` writes it), so a file without one is refused ("needs
  profile") rather than named after its stem: `load_controller(folder, "facts")` would otherwise make a
  profile called `facts`.
- **The dataclasses put their dicts in a fixed order** (`Switch.values` and `Controller.arrangements` in
  `ARRANGEMENTS` order, `Arrangement.slots` in `SLOTS` order) in `__post_init__`, so `controller_json` (the
  profile's block) and `dump_controller` (the file) are deterministic whatever order the input had.
- **Error paths:** each nested object is built through `_built(path, …)`, which prefixes the path
  (`arrangements.xbox.slots.south: an axis needs a sign`); `Controller`'s own messages carry their field
  (`labels must be …`, `arrangements: …`), so `controller_from` doesn't wrap them. `_record` checks each map's
  closed field set, so an unknown or missing field is a `ValueError` naming it, not a dataclass `TypeError`.
- **The atomic rule lives in `merge.py` as `ATOMIC = {("controller",)}`:** the merge treats that path as a leaf
  (deep-copied, one source entry). `resolve.py` is unchanged.
- **`_check_profiles` checks a `controller` block under a stand-in name** when the profile's name is missing or
  not text: the name problem is already reported, and passing `None` would add a misleading "needs profile".
- **`SIGNS = ("+", "-")`** joins the vocabularies beside `SLOTS`, as every other closed value set in the module is
  a tuple there.
- **Fix round 1 (coordinator's rulings on the review):**
  - a `controller:` block is refused in a chipset-matched profile, on every config tier: configuration.md
    (Validation, and the key reference) allows it only in a model or serial profile, since it describes one model's
    pad or one unit's back buttons. The rule fires only on a non-empty `match` map; an empty or malformed one is
    already reported by `_check_match`, and a second message for it would be noise;
  - `load_controller` refuses a file that isn't byte for byte `dump_controller`'s, as `load_stored` does, so a diff
    of an accept is exactly what changed;
  - `load_builtin` refuses a profiles.yaml `controller:` for a profile that has a models file, rather than letting
    the file overwrite it silently.

## Progress
- 2026-10-19 10:52 CDT: task file created; brief read.
- 2026-10-19 10:58 CDT: read architecture.md, appdata.py, config/{builtin,validate,merge,resolve,show}.py and
  their tests. Baseline `uv run pytest -q`: 807 passed, 1 skipped.
- 2026-10-19 10:58 CDT: Step 1 tests in tests/test_appdata.py (`NOVA`, `NOVA_WITHOUT_FORMAT_AND_PROFILE`, the
  round trip, seven refusals). RED: `uv run pytest -q tests/test_appdata.py -k controller` → collection error,
  `ImportError: cannot import name 'Signal' from 'reap.appdata'`: expected, none of the names exist yet.
- 2026-10-19 10:59 CDT: appdata: the vocabularies beside `SLOTS` (plus `SIGNS`), the six dataclasses and five
  functions after `Mapping`; `_lines` gained an `indent` parameter for the slots' depth. GREEN: 8 passed. The dump
  of the test's Nova is 67 lines (38 with one arrangement), the sizes the pre-flight's import produced.
- 2026-10-19 11:00 CDT: Step 5 tests: tests/test_builtin_data.py (attach; no such profile; named for another),
  tests/test_validate.py (user block passes, `labels: sega` refused; `format`/`profile` in a block refused),
  tests/test_resolve.py (the user's one-arrangement block replaces the model's whole), tests/test_config_show.py
  (one `controller` row). RED: 8 failed: KeyError `controller` / DID NOT RAISE (no models read), `profiles[0]:
  unknown key controller`, the merged block holding the model's `retro`, 68 `controller.…` rows. All expected.
- 2026-10-19 11:01 CDT: builtin `_attach_models`, validate `_check_controller`, merge `ATOMIC`, show's `controller`
  row. GREEN: 16 passed. Suite: 823 passed, 1 skipped on 3.13 and 3.11.
- 2026-10-19 11:03 CDT: self-review read of the whole diff. Fixed: `_DATE.match` with `$` let a trailing newline
  through (now `fullmatch`); one over-long line in validate.py and one in `controller_from`; appdata's module
  docstring now names the controller facts; dropped an `assert` in builtin.py (src has none elsewhere). Added
  `test_an_unreadable_models_file_is_a_config_error_naming_it` (bad JSON and a schema error both name the file).
  Spot-checked the untested messages in a scratch script (unknown field, unknown slot, sign without axis, bad sign,
  switch with one arrangement, no arrangements, a pad's missing fields, bad table, bad date, bad arrangement name,
  a nameless profile, a non-map block): each names its field. Suite: 824 passed, 1 skipped on 3.13 and 3.11.
- 2026-10-19 11:04 CDT: committed by name with the brief's subject line (7dc461e).
- 2026-10-19 11:13 CDT: fix round 1 from the task review, with the coordinator's rulings:
  (1) a chipset-matched profile may not carry `controller` (docs/topics/configuration.md:144-145, :194: model or
  serial only; "any tier" meant every config tier, not every match kind); (2) `load_controller` refuses a file
  that isn't byte for byte `dump_controller`'s (my concern 1); (3) `load_builtin` refuses a profiles.yaml
  `controller:` beside a models file for it (my concern 2); (4) the round-trip test pins a slot line and the line
  count. Task 3 writes `facts.json` through `dump_controller` and Task 4 through `save_controller`, so (2) holds
  for both.
- 2026-10-19 11:14 CDT: tests first: `test_a_hand_edited_models_file_is_refused` (format line re-indented; labels
  moved after switch: same JSON, different text), `test_only_a_model_or_serial_profile_carries_controller_facts`,
  `test_a_profiles_yaml_controller_beside_a_models_file_is_refused`, and the round-trip test's slot line and its 67
  lines. RED: `uv run pytest -q tests/test_appdata.py tests/test_validate.py tests/test_builtin_data.py` → 4 failed
  (DID NOT RAISE ConfigError, each), 141 passed. The extended round-trip test passed, since it pins existing output.
- 2026-10-19 11:15 CDT: implemented the three refusals (appdata `load_controller`, builtin `_attach_models`,
  validate `_check_profiles` through `match_tier`). GREEN: same command → 145 passed. Suite: 828 passed, 1 skipped
  on 3.13 and 3.11. Read the fix diff end to end. Committed as one fix commit, by name.
- 2026-10-19 13:42 CDT: fix round 1 re-reviewed clean (Opus 5.5; recorded in the SDD ledger,
  `.superpowers/sdd/impl-06-model-probe/progress.md`); task complete.

## Open / blocked
Nothing blocking. Concerns 1 and 2 were ruled on and are done in fix round 1. Concerns 3 (`SIGNS`) and 4 (the show
row's order) got no ruling; nothing was changed for them.
