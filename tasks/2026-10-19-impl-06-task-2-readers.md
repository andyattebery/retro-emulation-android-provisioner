# impl-06 Task 2: the probe's readers (reap.scan.models)

## Status: Done
Started: 2026-10-19 11:24 CDT · Updated: 2026-10-19 11:41 CDT
`reap.scan.models`'s readers built and committed, fix round 1 applied; 849 passed, 1 skipped on 3.13 and 3.11.
Awaiting re-review.

## Goal
Task 2 of impl-06 (brief: `.superpowers/sdd/impl-06-model-probe/task-2-brief.md`): a new module
`src/reap/scan/models.py` with the pure parsers the probe session (Task 3) drives: `KEYCODES`, `AXES`,
`parse_input_devices`, `parse_dumpsys_input`, `parse_key_layout`, `parse_abs_ranges`, `parse_getevent`,
`signal_from`, `parse_settings_list`, `settings_change`. Tests in `tests/test_scan_models.py`; a
`scan/models.py` row in `docs/architecture.md`'s module table (the `scan/cli.py` row is Task 3's).

## Decisions
Carried by the brief (not re-decided): Android's key layout grammar, first split name recorded;
`dumpsys input`'s Event Hub block matched by `Path:`; `AbsRange.value` is the resting value and the sign
is relative to it; `getevent` values signed 32-bit, device prefix optional; the warning texts verbatim
(ruling R3: the file name is Task 3's prefix, not `signal_from`'s).

Made here, where the brief is silent (each flagged in the report for the reviewer):
- **An axis line whose name `AXES` lacks** (e.g. `GENERIC_1`): the axis stays null with "abs code N is NAME in
  the key layout, which isn't in AXES", mirroring the brief's rule for a key name `KEYCODES` lacks. Without a
  rule it would be a `KeyError` mid-session.
- **A settings key on one side only** counts as changed, its missing side `None` (fix round 1's ruling; the
  first cut used the text `"null"`, which can't be told from a stored `"null"`). Skipping such keys would loop
  "nothing changed" on a model whose switch key is created by its first flip.

Fix round 1, the controller's rulings on the review (2026-10-19):
- **`invert` and `split` are kept in `KeyLayout`** (`inverted: frozenset[int]`, `splits: dict[int, tuple[int,
  str]]` of split value and high name, both defaulted; `axes` stays the name map, a split axis's entry its low
  name). The first cut kept only the name, so an inverted axis got the opposite sign and a split axis the low
  name for both halves. `signal_from` now reports as Android's JoystickInputMapper does: an inverted axis's
  sign flipped; a split axis the low name below the split value and the high name above, `+` either way, and
  nothing at the split value itself (both halves read 0 there).
- **An abs code with no axis line is a null axis** with "abs code N has no axis line in the key layout". The
  first cut kept the raw Linux code, which is a different valid Android axis (HAT_Y up recorded as 17,
  AXIS_LTRIGGER); Android gives such a code AXIS_GENERIC_n, never the raw code.
- **The no-range and no-axis-line warnings fire only for the abs event chosen**, as the key warnings do for the
  first press (R6: "a warning when it fires"). Abs events before it that stay inside a third of their range
  are skipped silently.
- **A key layout line whose code isn't a number is skipped**, so a press on it reads as "has no line in the key
  layout" rather than crashing the parse.
- **`parse_input_devices` keeps only blocks with an `eventN` handler**: `InputNode.event` is required and
  getevent needs it.
- **Fixtures:** the brief's `KL` has no line for 313 or 0x11, and its expected `KeyLayout` is verbatim, so the
  both-at-once and hat tests use a second excerpt, `GENERIC_KL` (Generic.kl's real `key 313 BUTTON_R2`,
  `axis 0x09 GAS`, `axis 0x11 HAT_Y`, plus `axis 0x00 X`, `key 113 VOLUME_MUTE`). The hat event on `KL`
  then exercises the no-axis-line path.

## Progress
- 2026-10-19 11:26 CDT: `tests/test_scan_models.py` written (the brief's eight tests verbatim, plus
  the tables, ranges, events, hat `-`, raw-code fallback, no-range fallback, unknown-name, no-events and
  settings-list cases). RED: `uv run pytest -q tests/test_scan_models.py` → `ModuleNotFoundError: No
  module named 'reap.scan.models'`, the failure the brief names.
- 2026-10-19 11:29 CDT: `src/reap/scan/models.py` implemented; `uv run pytest -q tests/test_scan_models.py`
  → 18 passed, then 19 with a stick test pinning the third-of-range threshold (a first event at 0xa0, 32
  from its rest of 128, inside a third of 0..255, is skipped). `docs/architecture.md` gained the
  `scan/models.py` row (the `scan/cli.py` row is Task 3's, per the controller). Suites: `uv run pytest -q`
  and `uv run --isolated --python 3.11 pytest -q` → 847 passed, 1 skipped each (828 + 19 new). Self-review
  done (report at `.superpowers/sdd/impl-06-model-probe/task-2-report.md`); committing
  `src/reap/scan/models.py`, `tests/test_scan_models.py`, `docs/architecture.md` and this file. Commit
  `7ccfe6f`.
- 2026-10-19 11:41 CDT: fix round 1 (three rulings, see Decisions). Tests first: the pinned `KeyLayout`
  values gained `splits={16: (128, "GAS")}` and `inverted=frozenset({5})`; new invert and split tests; the
  no-line test now expects `None` (and a key press beside it keeps its key); the one-sided settings test
  expects `None`. Five failed against the old code (`TypeError` on `splits`, `-` for the inverted and split
  axes, `Signal(axis=17)` for the no-line code, `"null"` for the missing side), then 21 passed. Suites: 849
  passed, 1 skipped on 3.13 and 3.11.
## Open / blocked
- For Task 3: `InputNode` carries no `jsN` handler, but Task 3's candidate rule ("nodes with a `jsN` among
  their `H: Handlers=`") needs it. The brief pins `InputNode`'s four fields, so Task 3 will have to extend
  `InputNode` (and this test's expected values) or read the handlers itself. Raised in the report.
