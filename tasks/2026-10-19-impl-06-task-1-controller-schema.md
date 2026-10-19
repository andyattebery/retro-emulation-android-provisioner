# impl-06 Task 1: the controller facts' schema, data/models/<profile>.json, attached to the profile

## Status: Done
Started: 2026-10-19 10:52 CDT · Updated: 2026-10-19 11:04 CDT
Implemented and committed on `impl-06-model-probe`; 824 passed, 1 skipped on 3.13 and 3.11. Awaiting the task review.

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
- **Not done, not in the brief:** `load_controller` doesn't refuse a file that isn't byte-for-byte
  `dump_controller`'s output (as `load_stored` does), and `load_builtin` doesn't refuse a hand-written
  `controller:` in profiles.yaml beside a models file (the file overwrites it).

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
- 2026-10-19 11:04 CDT: committed by name with the brief's subject line.

## Open / blocked
Nothing blocking. The two "not done" points under Decisions are for the reviewer to rule on, not defects found.
