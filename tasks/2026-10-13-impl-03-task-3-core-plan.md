# impl-03 Task 3: which cores to install (the core plan)

## Status: Done
Started: 2026-10-13 13:32 CDT · Updated: 2026-10-13 13:36 CDT
Brief's code and tests verbatim, 6 tests pass, whole suite green on 3.13 and 3.11; committed on the branch.

## Goal

Task 3 of `plans/2026-10-12-impl-03-retroarch-cores.md`, run as a subagent on branch
`impl-03-retroarch-cores`. Creates `src/reap/cores/plan.py`: `CorePlan`, `CORE_CHANGES`,
`wanted_cores`, `plan_cores`, `effective_record`; tests in `tests/test_core_plan.py`. Task 5's cores
step calls them.

Requirements: `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-3-brief.md` (code and tests
verbatim, commit subject `feat: core plan against the per-device record`). No rulings for this task.
Mechanism: `docs/topics/retroarch.md#which-cores`, `#build-choice`, `#the-record`.

## Decisions

- Built exactly as the brief says, no changes. *Why:* the dispatch says no rulings apply, and the case
  set below found no disagreement between the brief's code and `docs/topics/retroarch.md`.
- No tests beyond the brief's 6. *Why:* the brief fixes the count ("6 passed"). The extra cases (empty
  `firstInstallTime`, `retroarch: None` in state, a changed build with the same CRC, `--reinstall-cores`
  with updates off, real multi-build cores at GLES 2 and 3) were checked by hand instead; see Progress.

## Progress

- 2026-10-13 13:32 CDT: baseline whole suite `uv run pytest -q`: 327 passed, 2 skipped.
- 2026-10-13 13:32 CDT: brief's tests written verbatim. RED: `uv run pytest tests/test_core_plan.py -v`
  fails at collection with `ModuleNotFoundError: No module named 'reap.cores.plan'`, as the brief expects.
- 2026-10-13 13:33 CDT: brief's `plan.py` written verbatim. GREEN: 6 passed. Both files diffed against
  the brief's code blocks (lines 21-76 and 89-144 of the brief): identical.
- 2026-10-13 13:34 CDT: case set from the real built-in data (`src/reap/data/defaults.yaml`) through the
  real resolver, with a throwaway script (not committed):
  - 49 systems: 33 on RetroArch, 16 not (none of those 16 has a `core` key); none enabled by default.
  - 24 distinct cores, all defined in `cores`, none defined but unused; 6 are shared by more than one
    system (`genesis_plus_gx` by 5). Every built-in core lists `builds` explicitly; only
    `mupen64plus_next` has two (`_gles3` with `min_gles: 3`, then `_gles2`).
  - Empty config: `wanted_cores` is `[]`. Every system enabled: 24 cores, sorted, equal to the cores of
    the 33 RetroArch systems.
  - `plan_cores` with every build in the index: 24 `install` at GLES 3 and at GLES 2, `mupen64plus_next`
    taking `_gles3` then `_gles2`. Empty index: 24 `failed`, one reason
    (`no Android build for GLES 3 on the buildbot`), build and CRC None.
  - Against a record: matching -> 24 `unchanged`; stale CRCs -> 24 `update`, or 24 `update available`
    with `updates.cores` off; a different build with the same CRC -> 24 `update`; `--reinstall-cores`
    -> 24 `install`, also with stale CRCs and updates off.
  - `effective_record`: fresh state (`retroarch: {}`, `cores: {}`) -> `{}`; recorded time equal -> the
    record; different, `""`, or None -> `{}`; `retroarch: None` in state -> `{}`.
  - A user-added core without `builds` (`cores: {ppsspp: {}}` with a system on RetroArch using it) gets
    `builds: [{id: ppsspp}]` from resolve and plans `install`. `cores.ppsspp: null` is refused
    (`expected a map`), and a RetroArch system without a core is refused (`RetroArch needs a core`), so
    `plan_cores` indexing `values["cores"][core]["builds"]` can't miss.
- 2026-10-13 13:35 CDT: whole suite `uv run pytest -q` 333 passed, 2 skipped (3.13.16);
  `uv run --isolated --python 3.11 pytest -q` 333 passed, 2 skipped (3.11.17).
- 2026-10-13 13:36 CDT: self-review of both files, read end to end: nothing to fix. Committed on the
  branch with this file as `feat: core plan against the per-device record`. Report for the controller:
  `.superpowers/sdd/2026-10-12-impl-03-retroarch-cores/task-3-report.md`.

## Open / blocked

For Task 5 or the controller, not changed here (outside the brief):

- A core's `update available` carries no reason (`src/reap/cores/plan.py:55`), and Task 5's plan line
  prints action, core and build only. The apps step prints its reason on a second line
  (`src/reap/install/step.py:141-142`, for example "updates.apps is off"), so `reap plan` would say why
  an app isn't updated but not why a core isn't.
- When `dumpsys package` gives no `firstInstallTime`, `PackageInfo.first_install_time` is `""` and
  `effective_record` always returns `{}`. With Task 5's apply storing that `""`, every core would plan
  `install` on every run, so `reap plan` would never come back empty. Not seen on a device: the Nova's
  dumpsys carries the field (`docs/topics/devices.md:116`, the fixture in `tests/test_facts.py:71`).
- `plan_cores` calls a core `unchanged` only when the record's build **and** CRC match
  (`plan.py:49`); `docs/topics/retroarch.md#the-record` names only the CRC. It changes no real outcome:
  a different build is a different file with a different CRC, which the doc already covers.
