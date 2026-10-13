# impl-03 Task 5: the cores step

## Status: Done
Started: 2026-10-13 14:25 CDT · Updated: 2026-10-13 14:35 CDT
Brief's code plus rulings R1-R5; 8 tests in `tests/test_cores_commands.py`, whole suite green on 3.13
and 3.11; committed on the branch with this file. Step 5 (device) is the controller's.

## Goal

Task 5 of `plans/2026-10-12-impl-03-retroarch-cores.md`, run as a subagent on branch
`impl-03-retroarch-cores`. Creates `src/reap/cores/step.py` (`CoresStep`, `CoreWork`), adds it to
`pipeline.default_steps` (apps, grants, cores), adds `reap apply --reinstall-cores`, and
`tests/test_cores_commands.py`. Step 5 (real device) is not mine: the controller runs it with the user.

Requirements: `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-5-brief.md` (code and tests
verbatim), changed by `task-5-rulings.md` (R1-R5; a ruling beats the brief). Commit subject
`feat: the cores step`.

## Decisions

- `tests/test_cores_commands.py` imports `reap.cores.step` at the top, though no test names it. *Why:*
  R3's test is meant to fail when the step binds `reap.state.now` on import; run alone, without this
  import, the first import happens inside the patched test, the bound copy is the patch, and the test
  passes on the bug. Observed against the brief's code: alone 1 passed, with `tests/test_pipeline.py`
  1 failed.
- The brief's `run()` helper takes `config=CONFIG`, so R1 and R4's tests can write another config; the
  brief's own tests call it unchanged.
- R1's `lose_after` returns the adb calls tried after the loss, so the test can check "no further adb
  call" (the ruling's What) directly, not only through the outcomes.

## Progress

- 2026-10-13 14:25 CDT: read the rules, brief, rulings, `docs/spec.md`, `docs/architecture.md`,
  `docs/topics/retroarch.md`, `docs/topics/install.md`, `docs/topics/cli.md`, and the code the step
  consumes. Baseline `uv run pytest -q`: 342 passed, 2 skipped.
- 2026-10-13 14:26 CDT: `tests/test_cores_commands.py` extracted from the brief (its first code block).
  RED: 5 failed. `--reinstall-cores` unrecognized (argparse exit 1), no core pushed (KeyError on
  `dev.pushed`), no `cores:` problem lines in the plan.
- 2026-10-13 14:27 CDT: brief's `src/reap/cores/step.py` extracted verbatim (second code block);
  `pipeline.default_steps` and `add_apply_parser` edited exactly as the brief writes them. GREEN: 5
  passed; whole suite 347 passed, 2 skipped.
- 2026-10-13 14:30 CDT: ruling tests written (R1 lost device, R2 index 503, R3 `installed_at` under a
  patched `reap.state.now`, R4 held-back core update) and run against the brief's code: R1, R3, R4
  fail; R2 passes (the brief already makes the index the step's own problem). R1 probe (scratch
  script, not committed): the brief's loop downloads snes9x's zip and sends a second `mkdir -p` after
  the device is gone, and reports snes9x with the adb error. On the way, R3's test first passed against
  the brief's code when `tests/test_cores_commands.py` ran alone: `cli.main` imports the commands
  lazily, so `reap.cores.step` was first imported inside the patched test and bound the patched `now`.
  With `tests/test_pipeline.py` (which imports it at collection, as a whole-suite run does) it failed.
  Fixed by importing `reap.cores.step` at the top of the test file (see Decisions); then it fails alone
  too.
- 2026-10-13 14:31 CDT: rulings applied, each test GREEN after its change: R3 (`DeviceState.record_core`
  beside `record_app`; `step.py` no longer imports `now`), R1 (`except DeviceError` before
  `except ReapError` in the core loop, reusing `reap.install.apply.NOT_ATTEMPTED`), R4 (`plan_cores`
  gives "update available" the reason `updates.cores is off`; the step's new `_lines` prints a
  non-failed core's reason on a second line). R1 probe again: the loop stops after mgba's `mkdir -p`,
  snes9x's zip isn't fetched, only gambatte is recorded.
- 2026-10-13 14:32 CDT: docs: R2's sentence in `docs/architecture.md` (Errors) and bullet in
  `docs/topics/retroarch.md` (Index and CRC); R5's wording in `docs/topics/retroarch.md` (The record).
  Wrapped at <= 102 columns.
- 2026-10-13 14:33 CDT: whole suite 350 passed, 2 skipped on 3.13.16 and on 3.11.17
  (`--isolated`); also with `-W error`. `tests/test_cores_commands.py`: 8 tests.
- 2026-10-13 14:35 CDT: self-review, every changed file read end to end. Fixed one stale comment my R1
  change caused: the `except ReapError` in the core loop now names only `fetch_core` (sideload returns
  a core's own failures and raises only `DeviceError`, which the new branch takes). Suite re-run green
  on both Pythons. Committing on the branch with this file as `feat: the cores step`.

## Open / blocked

Not changed here (outside the brief and rulings), for the controller or the review:

- `_lines` (`src/reap/cores/step.py`) skips the reason line for a failed core, as R4 says; no command
  test covers that branch (the brief's tests and R4's have no failed core).
- R1 counts any `DeviceError` out of `sideload` as a lost device. `sideload` returns the two calls that
  fail on a live device (push, `am start`); the rest (`mkdir -p`, `date`, `logcat`, force-stop,
  `rm -f`) fail on a live device only in odd cases, such as a file named `/data/local/tmp/reap`, where
  "not attempted: the device was lost" would be misleading.
- `docs/topics/install.md` (Order of an apply) says apps not reached after a lost device are reported
  as not attempted; with R1 cores are too, and the doc doesn't say so. No ruling asks for it.
